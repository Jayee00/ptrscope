#!/usr/bin/env python3
"""Run a C++ program line by line and record what its memory looks like."""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import lldb

MAX_STEPS = 400
MAX_ELEMENTS = 64
MAX_DEPTH = 5

AGGREGATES = (lldb.eTypeClassArray, lldb.eTypeClassStruct, lldb.eTypeClassClass)
DEFAULT_OUT = os.path.expanduser("~/.cache/ptrscope/trace.json")


def describe(value, depth=0):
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


class Tracer:
    def __init__(self, source, binary, stdin_path, stdout_path):
        self.source = source
        self.binary = binary
        self.stdin_path = stdin_path
        self.stdout_path = stdout_path
        self.steps = []
        self.seen_vars = set()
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

            self.seen_vars.add(key)
            variables.append(describe(value))
        variables.sort(key=lambda node: node["addr"] or "", reverse=True)
        return variables

    def record_step(self, thread, error=None):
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
            "stdout": program_output,
            "error": error,
        })

    def run(self):
        debugger = lldb.SBDebugger.Create()
        debugger.SetAsync(False)
        target = debugger.CreateTarget(self.binary)
        target.BreakpointCreateByName("main", target.GetExecutable().GetFilename())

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
        while process.GetState() == lldb.eStateStopped and len(self.steps) < MAX_STEPS:
            thread = process.GetSelectedThread()
            frame = thread.GetFrameAtIndex(0)

            if thread.GetStopReason() in (lldb.eStopReasonException, lldb.eStopReasonSignal):
                self.record_step(thread, thread.GetStopDescription(200))
                break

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

            self.record_step(thread)
            thread.StepInto(lldb.eOnlyDuringStepping)

        self.hit_limit = process.GetState() == lldb.eStateStopped and len(self.steps) >= MAX_STEPS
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


def parse_args():
    parser = argparse.ArgumentParser(prog="ptrscope", description="See your C++ program's memory, one line at a time.")
    parser.add_argument("file", help="the .cpp file to run")
    parser.add_argument("-i", "--input", help="file to feed to the program as typed input")
    parser.add_argument("-o", "--out", default=DEFAULT_OUT, help="where to save the trace")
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
        tracer = Tracer(source, binary, args.input or os.devnull, program_output)
        tracer.run()

    os.makedirs(os.path.dirname(os.path.realpath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf8") as output:
        json.dump({"file": os.path.basename(source), "steps": tracer.steps, "exit_code": tracer.exit_code}, output)
    print(f"Traced {len(tracer.steps)} steps. Saved to {args.out}")


if __name__ == "__main__":
    main()
