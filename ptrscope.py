#!/usr/bin/env python3
"""Run a C++ program line by line and record what its memory looks like."""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import webbrowser

import lldb

DEFAULT_MAX_STEPS = 400
MAX_ELEMENTS = 64
MAX_DEPTH = 5
MAX_HEAP_BLOCKS = 40
MAX_RAW_BYTES = 32

ALLOCATORS = {"operator new", "operator new[]", "malloc"}
RELEASERS = {"operator delete", "operator delete[]", "free"}
AGGREGATES = (lldb.eTypeClassArray, lldb.eTypeClassStruct, lldb.eTypeClassClass)
ROOT = os.path.dirname(os.path.realpath(__file__))
# Every run overwrites this one file, so traces never pile up on disk.
DEFAULT_OUT = os.path.expanduser("~/.cache/ptrscope/trace.html")

# Heap blocks need each pointer's element type, which can't be stored as JSON.
pointee_types = {}


def describe(value, depth=0):
    node = describe_value(value, depth)
    if "children" not in node and 0 < node["size"] <= MAX_RAW_BYTES:
        error = lldb.SBError()
        raw = value.GetData().ReadRawData(error, 0, node["size"])
        if error.Success() and raw:
            node["bytes"] = [f"{byte:02x}" for byte in raw]
    return node


def describe_value(value, depth):
    kind = value.GetType()
    address = value.GetLoadAddress()
    node = {
        "name": value.GetName() or "",
        "type": kind.GetDisplayTypeName(),
        "addr": hex(address) if address != lldb.LLDB_INVALID_ADDRESS else None,
        "size": value.GetByteSize(),
    }

    if kind.IsReferenceType():
        target = value.Dereference()
        node.update(kind="reference", target=hex(target.GetLoadAddress()))
        node["value"] = target.GetSummary() or target.GetValue() or ""
        return node

    if kind.IsPointerType():
        target = value.GetValueAsUnsigned()
        pointee_types[target] = kind.GetPointeeType()
        node.update(kind="pointer", target=hex(target), null=target == 0)
        return node

    canonical = kind.GetCanonicalType().GetName() or ""
    if "basic_string" in canonical:
        node.update(kind="scalar", value=value.GetSummary() or "")
        return node

    type_class = kind.GetTypeClass()
    if type_class in AGGREGATES and depth < MAX_DEPTH:
        # Standard containers should show their elements, not private fields.
        is_std = canonical.startswith("std::")
        synthetic = value.GetSyntheticValue() if is_std else None
        source = synthetic if synthetic and synthetic.IsValid() else value
        total = source.GetNumChildren(MAX_ELEMENTS + 1)
        node["kind"] = "array" if type_class == lldb.eTypeClassArray or is_std else "struct"
        node["truncated"] = total > MAX_ELEMENTS
        node["children"] = [describe(source.GetChildAtIndex(i), depth + 1) for i in range(min(total, MAX_ELEMENTS))]
        return node

    node.update(kind="scalar", value=value.GetSummary() or value.GetValue() or "")
    return node


def has_initializer(line, name):
    """True if a declaration like `int x = 5;` or `int a[3] {}` gives the variable a value."""
    return re.search(rf"\b{re.escape(name)}\b\s*(\[[^\]]*\]\s*)?[=({{:]", line) is not None


def assigns(line, name):
    """True if a line stores into the variable, reads input into it, or hands out its address."""
    n = re.escape(name)
    return re.search(rf"\b{n}\b\s*(\[[^\]]*\]\s*)?([-+*/%&|^]?=(?!=)|\+\+|--)|(\+\+|--)\s*{n}\b|>>\s*{n}\b|&\s*{n}\b", line) is not None


def can_be_unset(node):
    """Plain values, pointers and arrays of them hold garbage until assigned. Class types construct themselves."""
    if node["type"].startswith("std::"):
        return False
    if node["kind"] in ("scalar", "pointer"):
        return True
    return node["kind"] == "array" and all(can_be_unset(child) for child in node["children"])


def mark_unset(node):
    node["unset"] = True
    for child in node.get("children", []):
        mark_unset(child)


def fingerprint(node):
    return json.dumps({key: node.get(key) for key in ("value", "target", "children")}, sort_keys=True)


def pointers_in(node):
    if node.get("kind") == "pointer" and not node.get("null"):
        yield node
    for child in node.get("children", []):
        yield from pointers_in(child)


def call_registers(target):
    """Return the registers holding a call's first argument and its result."""
    is_arm = target.GetTriple().startswith(("arm64", "aarch64"))
    return ("x0", "x0") if is_arm else ("rdi", "rax")


class Tracer:
    def __init__(self, source, binary, stdin_path, stdout_path, max_steps):
        self.source = source
        self.binary = binary
        self.stdin_path = stdin_path
        self.stdout_path = stdout_path
        self.max_steps = max_steps
        self.steps = []
        self.allocations = {}
        self.seen_vars = set()
        # Variables declared without a value, mapped to what they held when first seen.
        self.unset = {}
        with open(source, errors="replace") as code_file:
            self.code_lines = code_file.read().split("\n")
        self.exit_code = None
        self.hit_limit = False

    def in_user_code(self, frame):
        entry = frame.GetLineEntry()
        spec = entry.GetFileSpec()
        return spec.IsValid() and entry.GetLine() > 0 and os.path.realpath(spec.fullpath) == self.source

    def has_user_frame(self, thread):
        return any(self.in_user_code(thread.GetFrameAtIndex(i)) for i in range(thread.GetNumFrames()))

    def frame_variables(self, frame, is_top):
        options = lldb.SBVariablesOptions()
        options.SetIncludeArguments(True)
        options.SetIncludeLocals(True)
        options.SetIncludeStatics(False)
        options.SetInScopeOnly(True)
        options.SetUseDynamic(lldb.eNoDynamicValues)
        values = frame.GetVariables(options)
        line = frame.GetLineEntry().GetLine()

        variables = []
        for i in range(values.GetSize()):
            value = values.GetValueAtIndex(i)
            declared_on = value.GetDeclaration().GetLine()
            is_argument = value.GetValueType() == lldb.eValueTypeVariableArgument
            key = (frame.GetCFA(), value.GetName(), declared_on)

            # Locals exist before their declaration runs, holding garbage.
            # Hide them until then, but keep loop variables once they appear.
            not_declared_yet = declared_on >= line if is_top else declared_on > line
            if not is_argument and not_declared_yet and key not in self.seen_vars:
                continue

            node = describe(value)
            if key not in self.seen_vars:
                self.seen_vars.add(key)
                declaration = self.source_line(declared_on)
                if not is_argument and can_be_unset(node) and not has_initializer(declaration, node["name"]):
                    self.unset[key] = fingerprint(node)
            elif key in self.unset and self.steps:
                last_line = self.steps[-1]["line"]
                # A value can also change through a reference, but only trust that once a whole line has run.
                finished_line = last_line != line
                if finished_line and (assigns(self.source_line(last_line), node["name"]) or fingerprint(node) != self.unset[key]):
                    del self.unset[key]
            if key in self.unset:
                mark_unset(node)
            variables.append(node)
        variables.sort(key=lambda node: node["addr"] or "", reverse=True)
        return variables

    def source_line(self, number):
        return self.code_lines[number - 1] if 0 < number <= len(self.code_lines) else ""

    def find_allocation(self, address):
        for start, info in self.allocations.items():
            if start <= address < start + max(info["size"], 1):
                return start, info
        return None, None

    def heap_blocks(self, target, frames):
        pending = [p for frame in frames for variable in frame["vars"] for p in pointers_in(variable)]
        reachable = set()

        while pending and len(reachable) < MAX_HEAP_BLOCKS:
            pointer_target = int(pending.pop()["target"], 16)
            start, info = self.find_allocation(pointer_target)
            if info is None or start in reachable:
                continue
            info["referenced"] = True
            reachable.add(start)
            if info["freed"]:
                continue

            element = pointee_types.get(pointer_target)
            if element is None or element.GetByteSize() == 0 or element.GetBasicType() == lldb.eBasicTypeVoid:
                continue
            cells = []
            count = min(info["size"] // element.GetByteSize(), MAX_ELEMENTS)
            for index in range(count):
                address = lldb.SBAddress(start + index * element.GetByteSize(), target)
                cell = describe(target.CreateValueFromAddress(f"[{index}]", address, element), 1)
                cells.append(cell)
                pending.extend(pointers_in(cell))
            info.update(cells=cells, type=element.GetDisplayTypeName())

        # Blocks no pointer can reach anymore stay listed so leaks are visible.
        return [{
            "addr": hex(start),
            "size": info["size"],
            "type": info.get("type", ""),
            "freed": info["freed"],
            "pointed_to": start in reachable,
            "cells": info.get("cells", []),
        } for start, info in sorted(self.allocations.items()) if info.get("referenced")]

    def track_heap_call(self, thread, called, registers):
        argument, result = registers
        first_argument = thread.GetFrameAtIndex(0).FindRegister(argument).GetValueAsUnsigned()
        thread.StepOut()
        if called in RELEASERS:
            if first_argument in self.allocations:
                self.allocations[first_argument]["freed"] = True
        elif self.has_user_frame(thread):
            pointer = thread.GetFrameAtIndex(0).FindRegister(result).GetValueAsUnsigned()
            self.allocations[pointer] = {"size": first_argument, "freed": False}

    def record_step(self, target, thread, error=None):
        frames = []
        for i in range(thread.GetNumFrames()):
            frame = thread.GetFrameAtIndex(i)
            if self.in_user_code(frame):
                frames.append({
                    "fn": frame.GetFunctionName() or "?",
                    "line": frame.GetLineEntry().GetLine(),
                    "vars": self.frame_variables(frame, is_top=not frames),
                })
        with open(self.stdout_path, errors="replace") as output:
            program_output = output.read()
        self.steps.append({
            "line": frames[0]["line"] if frames else 0,
            "frames": frames,
            "heap": self.heap_blocks(target, frames),
            "stdout": program_output,
            "error": error,
        })

    def run(self):
        debugger = lldb.SBDebugger.Create()
        debugger.SetAsync(False)
        # Stop inside library calls so new and delete can be seen as they happen.
        debugger.HandleCommand("settings set target.process.thread.step-in-avoid-nodebug false")
        target = debugger.CreateTarget(self.binary)
        target.BreakpointCreateByName("main", target.GetExecutable().GetFilename())
        registers = call_registers(target)

        launch = lldb.SBLaunchInfo([])
        launch.SetWorkingDirectory(os.path.dirname(self.source))
        launch.AddOpenFileAction(0, self.stdin_path, True, False)
        launch.AddOpenFileAction(1, self.stdout_path, False, True)
        launch.AddOpenFileAction(2, self.stdout_path, False, True)
        error = lldb.SBError()
        process = target.Launch(launch, error)
        if error.Fail():
            sys.exit(f"Could not start the program: {error.GetCString()}")

        output_unbuffered = False
        while process.GetState() == lldb.eStateStopped and len(self.steps) < self.max_steps:
            thread = process.GetSelectedThread()
            frame = thread.GetFrameAtIndex(0)

            if thread.GetStopReason() in (lldb.eStopReasonException, lldb.eStopReasonSignal):
                self.record_step(target, thread, thread.GetStopDescription(200))
                break

            symbol = frame.GetSymbol()
            at_entry = symbol.IsValid() and frame.GetPC() == symbol.GetStartAddress().GetLoadAddress(target)
            called = (symbol.GetName() or "").split("(")[0] if at_entry else ""
            if called in ALLOCATORS or called in RELEASERS:
                self.track_heap_call(thread, called, registers)
                continue

            if not self.in_user_code(frame):
                if self.has_user_frame(thread):
                    thread.StepOut()
                else:
                    process.Continue()
                continue

            if not output_unbuffered:
                # Output sent to a file would otherwise only appear at exit.
                stream = "__stdoutp" if sys.platform == "darwin" else "stdout"
                frame.EvaluateExpression(f"(int)setvbuf({stream}, nullptr, 2, 0)")
                output_unbuffered = True

            self.record_step(target, thread)
            thread.StepInto(lldb.eOnlyDuringStepping)

        self.hit_limit = process.GetState() == lldb.eStateStopped and len(self.steps) >= self.max_steps
        if process.GetState() == lldb.eStateExited:
            self.exit_code = process.GetExitStatus()
        else:
            process.Kill()
        lldb.SBDebugger.Destroy(debugger)


def compile_program(source, binary):
    compiler = os.environ.get("CXX", "clang++")
    command = [compiler, "-std=c++20", "-Wall", "-Wextra", "-g", "-O0", source, "-o", binary]
    if subprocess.run(command).returncode != 0:
        sys.exit("Fix the compile errors above, then run ptrscope again.")


def write_page(tracer, out_path):
    with open(tracer.source, errors="replace") as code_file:
        code = code_file.read()
    trace = {
        "file": os.path.basename(tracer.source),
        "code": code,
        "steps": tracer.steps,
        "exit_code": tracer.exit_code,
        "hit_limit": tracer.hit_limit,
        "max_steps": tracer.max_steps,
    }
    with open(os.path.join(ROOT, "viewer.html"), encoding="utf8") as template:
        page = template.read()
    # Encode every "<" so text like "</script>" or "<!--" in the user's code can't break out of the page's script.
    payload = json.dumps(trace).replace("<", "\\u003c")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf8") as output:
        output.write(page.replace("/*TRACE*/null", payload))


def parse_args():
    parser = argparse.ArgumentParser(prog="ptrscope", description="See your C++ program's memory, one line at a time.")
    parser.add_argument("file", help="the .cpp file to run")
    parser.add_argument("-i", "--input", help="file to feed to the program as typed input")
    parser.add_argument("-o", "--out", default=DEFAULT_OUT, help="where to save the page")
    parser.add_argument("--no-open", action="store_true", help="save the page without opening a browser")
    parser.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS, help="stop after this many steps (default: %(default)s)")
    return parser.parse_args()


def main():
    args = parse_args()
    source = os.path.realpath(args.file)
    if not os.path.isfile(source):
        sys.exit(f"File not found: {args.file}")

    with tempfile.TemporaryDirectory() as workspace:
        binary = os.path.join(workspace, "program")
        program_output = os.path.join(workspace, "output.txt")
        open(program_output, "w").close()
        compile_program(source, binary)
        tracer = Tracer(source, binary, args.input or os.devnull, program_output, args.max_steps)
        tracer.run()

    out_path = os.path.realpath(args.out)
    write_page(tracer, out_path)
    print(f"Traced {len(tracer.steps)} steps. Saved to {out_path}")
    if not args.no_open:
        webbrowser.open(pathlib.Path(out_path).as_uri())


if __name__ == "__main__":
    main()
