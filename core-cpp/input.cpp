#include <iostream>

(int factorial (int n)
  ((if (n <= 1)
       (1)
       (n * (factorial (n - 1))))))

(int main ()
  (int number)

  (std::cout << "Enter a positive integer: ")
  (std::cin >> number)

  (if (number < 0)
      (std::cout << "Factorial is not defined for negative numbers." << std::endl)
      (int result = (factorial number))
      (std::cout << "The factorial of " << number << " is " << result << std::endl))

  (return 0))
