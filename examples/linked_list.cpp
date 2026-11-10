#include <iostream>

struct Node {
    int value;
    Node* next;
};

Node* push(Node* head, int value) {
    return new Node{value, head};
}

Node* reverse(Node* head) {
    Node* previous = nullptr;
    while (head != nullptr) {
        Node* following = head->next;
        head->next = previous;
        previous = head;
        head = following;
    }
    return previous;
}

void freeList(Node* head) {
    while (head != nullptr) {
        Node* following = head->next;
        delete head;
        head = following;
    }
}

int main() {
    Node* list = nullptr;
    list = push(list, 3);
    list = push(list, 2);
    list = push(list, 1);

    list = reverse(list);
    std::cout << "First value: " << list->value << std::endl;

    freeList(list);
    list = nullptr;

    return 0;
}
