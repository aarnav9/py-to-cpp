#include <iostream>
#include <chrono>

int rec_add(int n, int k) {
    int result = 0;
    for (int i = 0; i < n; ++i) {
        result += k;
    }
    return result;
}

int dpndnt(int n, int k) {
    return n * k;
}

int innt(int n, int k) {
    int x = n + 1;
    return dpndnt(x, k);
}

int main() {
    auto start = std::chrono::high_resolution_clock::now();

    rec_add(1215752192, 4);
    innt(17, 4);

    auto end = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double, std::milli> elapsed = end - start;
    std::cout << "Sequential execution time: " << elapsed.count() << " ms\n";

    return 0;
}