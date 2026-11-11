#include <iostream>

int main() {
    int score = 42;
    int* pointer = &score;
    std::cout << *pointer << std::endl;

    pointer = nullptr;
    std::cout << *pointer << std::endl;

    return 0;
}
