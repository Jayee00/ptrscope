#include <iostream>

// One stop on the route, stored on the heap
struct Planet {
    int id;
    double distance;
    Planet* next;
};

// The & means this edits the caller's variable, not a copy
void burnFuel(int& fuel, int amount) {
    fuel -= amount;
}

// Each call gets its own stack frame until n reaches 0
int countdown(int n) {
    if (n == 0) {
        return 0;
    }
    return 1 + countdown(n - 1);
}

// Create a planet on the heap at the front of the route
Planet* addPlanet(Planet* head, int id, double distance) {
    return new Planet{id, distance, head};
}

// Flip every arrow without moving any planet
Planet* reverseRoute(Planet* head) {
    Planet* previous = nullptr;
    while (head != nullptr) {
        Planet* following = head->next;
        head->next = previous;
        previous = head;
        head = following;
    }
    return previous;
}

void printRoute(const Planet* head) {
    for (const Planet* stop = head; stop != nullptr; stop = stop->next) {
        std::cout << "Planet " << stop->id << " -> ";
    }
    std::cout << "home" << std::endl;
}

void freeRoute(Planet* head) {
    while (head != nullptr) {
        Planet* following = head->next;
        delete head;
        head = following;
    }
}

int main() {
    // Stack variables and a pointer aimed at one of them
    int fuel = 100;
    int* gauge = &fuel;
    *gauge = 90;
    burnFuel(fuel, 15);
    std::cout << "Fuel left: " << fuel << std::endl;

    // Array cells sit side by side, 4 bytes apart
    int shields[4] = {10, 20, 30, 40};
    int* cell = shields;
    cell += 2;
    *cell = 99;

    // Watch the stack grow and shrink
    int launchIn = countdown(3);
    std::cout << "Launch in: " << launchIn << std::endl;

    // Heap memory linked together with pointers
    Planet* route = nullptr;
    route = addPlanet(route, 3, 9.5);
    route = addPlanet(route, 2, 5.2);
    route = addPlanet(route, 1, 1.5);
    printRoute(route);

    route = reverseRoute(route);
    printRoute(route);

    freeRoute(route);
    route = nullptr;

    return 0;
}
