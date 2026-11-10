#include <iostream>

void addBonus(int& score, int bonus) {
    score += bonus;
}

int main() {
    int score = 10;
    int* tracker = &score;
    *tracker = 20;
    addBonus(score, 5);

    int levels[3] = {1, 2, 3};
    levels[1] = score;

    std::cout << "Score: " << score << std::endl;
    return 0;
}
