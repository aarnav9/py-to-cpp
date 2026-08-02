import re

class Transpiler:
    def __init__(self):
        self.indent_level = 0
        self.variable_scopes = [{}]

    def tokenize(self, code):
        # Split the code into tokens, preserving parentheses and curly braces
        return re.findall(r'\(|\)|\{|\}|[^\s\(\)\{\}]+', code)

    def indent(self):
        return "    " * self.indent_level

    def transpile(self, code):
        tokens = self.tokenize(code)
        return self.process_tokens(tokens)

    def process_tokens(self, tokens):
        result = []
        i = 0
        while i < len(tokens):
            if tokens[i] == '(':
                i += 1
                node_type = tokens[i]
                i += 1
                if node_type in ['int', 'void']:
                    result.append(self.handle_function_declaration(node_type, tokens, i))
                elif node_type == 'if':
                    result.append(self.handle_if_statement(tokens, i))
                elif node_type == 'make':
                    result.append(self.handle_make_statement(tokens, i))
                else:
                    result.append(self.handle_function_call(node_type, tokens, i))
                # Find the closing parenthesis
                parenthesis_count = 1
                while parenthesis_count > 0:
                    i += 1
                    if tokens[i] == '(':
                        parenthesis_count += 1
                    elif tokens[i] == ')':
                        parenthesis_count -= 1
            elif tokens[i] in ['{', '}']:
                result.append(tokens[i])
                i += 1
            else:
                result.append(tokens[i])
                i += 1
        return ' '.join(result)

    def handle_function_declaration(self, return_type, tokens, i):
        func_name = tokens[i]
        i += 1
        params = []
        while tokens[i] != '{':
            if tokens[i] not in ['(', ')']:
                params.append(tokens[i])
            i += 1
        self.variable_scopes.append({})  # New scope for function
        body = self.process_tokens(tokens[i:])
        self.variable_scopes.pop()  # End of function scope
        return f"{return_type} {func_name}({' '.join(params)}) {body}"

    def handle_if_statement(self, tokens, i):
        condition = []
        while tokens[i] != '{':
            if tokens[i] not in ['(', ')']:
                condition.append(tokens[i])
            i += 1
        body = self.process_tokens(tokens[i:])
        return f"if ({' '.join(condition)}) {body}"

    def handle_make_statement(self, tokens, i):
        type_name = tokens[i]
        i += 1
        args = []
        while tokens[i] != ')':
            if tokens[i] not in ['(', ')']:
                args.append(tokens[i])
            i += 1
        # Decide on smart pointer type based on usage
        ptr_type = self.decide_smart_pointer_type(type_name)
        return f"{ptr_type}<{type_name}>({', '.join(args)})"

    def handle_function_call(self, func_name, tokens, i):
        args = []
        while tokens[i] != ')':
            if tokens[i] not in ['(', ')']:
                args.append(tokens[i])
            i += 1
        return f"{func_name}({', '.join(args)})"

    def decide_smart_pointer_type(self, type_name):
        # This is a placeholder for more sophisticated analysis
        # In a real implementation, you'd analyze usage patterns
        return "std::unique_ptr"

# Example usage
transpiler = Transpiler()
input_code = """
(int factorial (int n) {
    (if (n <= 1) {
        (return 1);
    } else {
        (return (n * (factorial (n - 1))));
    })
})

(int main () {
    (int number);
    (std::cout << "Enter a positive integer: ");
    (std::cin >> number);
    (if (number < 0) {
        (std::cout << "Factorial is not defined for negative numbers." << std::endl);
    } else {
        (int result = (factorial number));
        (std::cout << "The factorial of " << number << " is " << result << std::endl);
    })
    (return 0);
})
"""

output_code = transpiler.transpile(input_code)
print(output_code)