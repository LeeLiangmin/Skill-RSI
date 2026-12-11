#include <iostream>
int route(int c) {
  if (c == 1) return 2;
  if (c == 2) return 4;
  return 0;
}
int main() { std::cout << route(1) << std::endl; }
