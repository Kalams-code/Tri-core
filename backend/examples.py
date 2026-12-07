"""Built-in sample programs for C, C++, and Java."""

EXAMPLES = {
    "c": [
        {
            "id": "c_fibonacci",
            "title": "Recursive Fibonacci (C)",
            "source": """#include <stdio.h>

int fib(int n) {
    if (n <= 1) {
        return n;
    }
    return fib(n - 1) + fib(n - 2);
}

int main() {
    int limit = 8;
    printf("Fibonacci sequence (%d terms):\\n", limit);
    for (int i = 0; i < limit; i++) {
        printf("%d ", fib(i));
    }
    printf("\\n");
    return 0;
}
""",
        },
        {
            "id": "c_arrays",
            "title": "Array Sum & Optimization Demo (C)",
            "source": """#include <stdio.h>

int main() {
    int arr[5] = {10, 20, 30, 40, 50};
    int sum = 0;
    int bonus = (2 + 3) * 4; // Constant folded by optimizer

    for (int i = 0; i < 5; i++) {
        sum += arr[i];
    }

    printf("Array sum = %d\\n", sum);
    printf("Total with bonus = %d\\n", sum + bonus);
    return 0;
}
""",
        },
        {
            "id": "c_scanf",
            "title": "Interactive Input with scanf (C)",
            "source": """#include <stdio.h>

int main() {
    int a, b;
    printf("Enter two numbers:\\n");
    scanf("%d %d", &a, &b);
    printf("%d + %d = %d\\n", a, b, a + b);
    return 0;
}
""",
        },
    ],
    "cpp": [
        {
            "id": "cpp_factorial",
            "title": "Factorial & Conditionals (C++)",
            "source": """#include <iostream>
using namespace std;

int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int main() {
    for (int i = 1; i <= 6; i++) {
        cout << i << "! = " << factorial(i) << endl;
    }
    return 0;
}
""",
        },
        {
            "id": "cpp_primes",
            "title": "Prime Number Finder (C++)",
            "source": """#include <iostream>
using namespace std;

bool isPrime(int n) {
    if (n < 2) return false;
    for (int d = 2; d * d <= n; d++) {
        if (n % d == 0) {
            return false;
        }
    }
    return true;
}

int main() {
    cout << "Primes up to 30:" << endl;
    for (int i = 2; i <= 30; i++) {
        if (isPrime(i)) {
            cout << i << " ";
        }
    }
    cout << endl;
    return 0;
}
""",
        },
    ],
    "java": [
        {
            "id": "java_hello",
            "title": "OOP Class & Loops (Java)",
            "source": """public class Main {
    public static int square(int x) {
        return x * x;
    }

    public static void main(String[] args) {
        int base = 2 + 3;
        System.out.println("Squares from 1 to " + base + ":");
        for (int i = 1; i <= base; i++) {
            System.out.println(i + "^2 = " + square(i));
        }
    }
}
""",
        },
        {
            "id": "java_arrays",
            "title": "Array Max Finder (Java)",
            "source": """public class Main {
    public static void main(String[] args) {
        int[] nums = {14, 72, 35, 91, 48};
        int max = nums[0];

        for (int i = 1; i < 5; i++) {
            if (nums[i] > max) {
                max = nums[i];
            }
        }
        System.out.println("Maximum value = " + max);
    }
}
""",
        },
        {
            "id": "java_scanner",
            "title": "Interactive Input with Scanner (Java)",
            "source": """import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        System.out.println("Enter two integers:");
        int x = sc.nextInt();
        int y = sc.nextInt();
        System.out.println("Sum = " + (x + y));
    }
}
""",
        },
    ],
}
