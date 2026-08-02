import re
from collections import defaultdict

class Transpiler:
    def __init__(self):
        self.variables = defaultdict(lambda: {'type': None, 'scope': 0, 'is_make': False})
        self.current_scope = 0
        self.in_function = False

    def transpile(self, input_code):
        lines = input_code.split('\n')
        output_lines = ['#include <memory>', '']
        
        for line in lines:
            output_lines.extend(self.process_line(line))
        
        return '\n'.join(output_lines)

    def process_line(self, line):
        output_lines = []
        
        # Handle scope changes
        if '{' in line:
            self.current_scope += 1
            if 'int main' in line or 'void' in line or 'int ' in line and '(' in line:
                self.in_function = True
        if '}' in line:
            self.current_scope -= 1
            self.clean_scope()
            if self.current_scope == 0:
                self.in_function = False

        # Handle make keyword
        if 'make' in line:
            output_lines.append(self.handle_make(line))
        # Handle assignments
        elif '=' in line and not line.strip().startswith('if') and not line.strip().startswith('while'):
            output_lines.append(self.handle_assignment(line))
        # Handle function calls
        elif re.search(r'\w+\s*\(', line) and self.in_function:
            output_lines.append(self.handle_function_call(line))
        # Handle function declarations
        elif re.search(r'\w+\s+\w+\s*\(', line) and not self.in_function:
            output_lines.append(self.handle_function_declaration(line))
        # Pass through other lines unchanged
        else:
            output_lines.append(line)

        return output_lines

    def handle_make(self, line):
        match = re.match(r'([\w:]+)\s*\*\s*(\w+)\s*=\s*make\s*\((.*)\)\s*;', line)
        if match:
            type_, var_name, args = match.groups()
            self.variables[var_name] = {'type': type_, 'scope': self.current_scope, 'is_make': True}
            return f'auto {var_name} = std::make_unique<{type_}>({args});'
        return line

    def handle_assignment(self, line):
        match = re.match(r'([\w:]+)?\s*\*?\s*(\w+)\s*=\s*(\w+)\s*;', line)
        if match:
            type_, left, right = match.groups()
            if right in self.variables and self.variables[right]['is_make']:
                if type_:
                    self.variables[left] = {'type': type_, 'scope': self.current_scope, 'is_make': False}
                    return f'{type_}& {left} = *{right};'
                else:
                    self.variables[left] = self.variables[right]
                    return f'auto& {left} = *{right};'
        return line

    def handle_function_call(self, line):
        for var_name in self.variables:
            if var_name in line and self.variables[var_name]['is_make']:
                line = line.replace(f'{var_name})', f'(*{var_name}))')
        return line

    def handle_function_declaration(self, line):
        match = re.match(r'(.*)\s+(\w+)\s*\((.*)\)', line)
        if match:
            return_type, func_name, params = match.groups()
            new_params = []
            for param in params.split(','):
                param = param.strip()
                if '*' in param:
                    type_, name = param.rsplit('*', 1)
                    new_params.append(f'{type_.strip()}& {name.strip()}')
                else:
                    new_params.append(param)
            return f'{return_type} {func_name}({", ".join(new_params)})'
        return line

    def clean_scope(self):
        to_remove = [var for var, info in self.variables.items() if info['scope'] > self.current_scope]
        for var in to_remove:
            del self.variables[var]

def main():
    transpiler = Transpiler()
    input_code = '''
#include <iostream>

class ComplexObject {
public:
    ComplexObject(int x, double y) : x_(x), y_(y) {}
    void print() { std::cout << x_ << ", " << y_ << std::endl; }
private:
    int x_;
    double y_;
};

void use_object(ComplexObject* obj) {
    obj->print();
}

int main() {
    ComplexObject* obj1 = make(ComplexObject, 5, 3.14);
    ComplexObject* obj2 = obj1;
    use_object(obj1);
    use_object(obj2);
    return 0;
}
'''
    output_code = transpiler.transpile(input_code)
    print(output_code)

if __name__ == "__main__":
    main()