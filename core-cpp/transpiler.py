import re
import os
import ast
import numpy as np
from scipy.sparse.csgraph import connected_components

class Transpiler:
    def __init__(self):
        self.functions = {}
        self.dependencies = {}
        self.function_complexities = {}
        self.all_params = set()
        self.adjacency_matrix = None

    def parse_function(self, func_str):
        pattern = r'function -> (\w+)\((.*?)\) -> synch\((.*?)\) -> (\w+) \{([\s\S]*?)\}'
        match = re.match(pattern, func_str)
        if match:
            name, params, synch, return_type, body = match.groups()
            params_list = [p.strip() for p in params.split(',')] if params else []
            self.functions[name] = {
                'params': params_list,
                'synch': [s.strip() for s in synch.split(',')] if synch.strip() else [],
                'return_type': return_type,
                'body': body.strip()
            }
            self.dependencies[name] = self.functions[name]['synch']
            self.function_complexities[name] = self.estimate_complexity(body)
            self.all_params.update(params_list)

    def estimate_complexity(self, body):
        try:
            tree = ast.parse(body)
            analyzer = ComplexityAnalyzer()
            analyzer.visit(tree)
            return analyzer.complexity
        except SyntaxError:
            return self.simple_complexity_estimate(body)

    def simple_complexity_estimate(self, body):
        lines = body.split('\n')
        complexity = len(lines)
        complexity += body.count('for') * 10
        complexity += body.count('while') * 10
        complexity += body.count('if') * 2
        return complexity

    def build_adjacency_matrix(self):
        func_names = list(self.functions.keys())
        n = len(func_names)
        self.adjacency_matrix = np.zeros((n, n), dtype=int)
        
        for i, func in enumerate(func_names):
            for dep in self.dependencies[func]:
                if dep in func_names:
                    j = func_names.index(dep)
                    self.adjacency_matrix[i, j] = 1
                    self.adjacency_matrix[j, i] = 1  # Undirected graph

    def group_functions(self):
        n_components, labels = connected_components(self.adjacency_matrix, directed=False)
        groups = [[] for _ in range(n_components)]
        func_names = list(self.functions.keys())
        
        for i, label in enumerate(labels):
            groups[label].append(func_names[i])
        
        return groups

    def should_parallelize(self, func_name):
        func = self.functions[func_name]
        complexity = self.function_complexities[func_name]
        param_count = len(func['params'])
        dependency_count = len(self.dependencies[func_name])
        body_size = len(func['body'])

        score = (
            complexity * 0.5 +
            param_count * 5 +
            dependency_count * -10 +
            body_size * 0.1
        )

        if 'for' in func['body'] or 'while' in func['body']:
            score += 20
        if func['return_type'] == 'void':
            score += 10
        if any(param.startswith('std::vector') for param in func['params']):
            score += 15
        if func_name in func['body']:
            score -= 30

        return score > 50

    def transpile(self, code):
        func_defs = re.findall(r'function ->([\s\S]*?)\n}', code)
        for func_def in func_defs:
            self.parse_function(f"function ->{func_def}\n}}")

        self.build_adjacency_matrix()
        return self.generate_cpp_code()

    def generate_cpp_code(self):
        cpp_code = """
#include <iostream>
#include <thread>
#include <future>
#include <vector>
#include <unordered_map>
#include <functional>
#include <chrono>

class FunctionExecutor {
private:
    std::unordered_map<std::string, std::function<void()>> functions;
    std::unordered_map<std::string, std::vector<std::string>> dependencies;
    std::unordered_map<std::string, bool> should_parallelize;
    std::vector<std::vector<std::string>> function_groups;

public:
    void addFunction(const std::string& name, std::function<void()> func, const std::vector<std::string>& deps, bool parallelize) {
        functions[name] = func;
        dependencies[name] = deps;
        should_parallelize[name] = parallelize;
    }

    void setFunctionGroups(const std::vector<std::vector<std::string>>& groups) {
        function_groups = groups;
    }

    void executeAll() {
        std::vector<std::future<void>> group_futures;

        for (const auto& group : function_groups) {
            group_futures.push_back(std::async(std::launch::async, [this, &group]() {
                std::vector<std::future<void>> func_futures;
                for (const auto& func_name : group) {
                    if (should_parallelize[func_name]) {
                        func_futures.push_back(std::async(std::launch::async, [this, func_name]() {
                            executeFunctionWithDependencies(func_name);
                        }));
                    } else {
                        executeFunctionWithDependencies(func_name);
                    }
                }
                for (auto& future : func_futures) {
                    future.wait();
                }
            }));
        }

        for (auto& future : group_futures) {
            future.wait();
        }
    }

private:
    void executeFunctionWithDependencies(const std::string& name) {
        for (const auto& dep : dependencies[name]) {
            if (should_parallelize[dep]) {
                functions[dep]();
            } else {
                executeFunctionWithDependencies(dep);
            }
        }
        functions[name]();
    }
};

"""

        # Add function declarations
        for name, func in self.functions.items():
            params = ', '.join(func['params'])
            cpp_code += f"{func['return_type']} {name}({params});\n"

        cpp_code += "\n"

        # Add function implementations
        for name, func in self.functions.items():
            params = ', '.join(func['params'])
            cpp_code += f"{func['return_type']} {name}({params}) {{\n{func['body']}\n}}\n\n"

        # Add main function
        cpp_code += "int main() {\n"
        cpp_code += "    FunctionExecutor executor;\n\n"

        # Declare variables for function parameters
        for param in self.all_params:
            param_type, param_name = param.rsplit(' ', 1)
            cpp_code += f"    {param_type} {param_name} = 0;  // Initialize with a default value\n"
        cpp_code += "\n"

        # Add functions to executor
        for name, func in self.functions.items():
            if name != "main":
                param_names = [p.split()[-1] for p in func['params']]
                param_names_str = ', '.join(param_names)
                deps = ', '.join(f'"{dep}"' for dep in self.dependencies[name])
                should_parallelize = self.should_parallelize(name)
                cpp_code += f'    executor.addFunction("{name}", [&]() {{ auto result = {name}({param_names_str}); std::cout << "{name} result: " << result << std::endl; }}, {{{deps}}}, {str(should_parallelize).lower()});\n'

        # Set function groups
        function_groups = self.group_functions()
        cpp_code += f"\n    executor.setFunctionGroups({function_groups});\n"

        # Execute the main function's body
        main_func = self.functions.get("main")
        if main_func:
            cpp_code += f"\n    // Execute main function's body\n{main_func['body']}\n"

        cpp_code += """
    auto start = std::chrono::high_resolution_clock::now();
    executor.executeAll();
    auto end = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double, std::milli> elapsed = end - start;
    std::cout << "Execution time: " << elapsed.count() << " ms\\n";
    return 0;
}
"""

        return cpp_code

class ComplexityAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.complexity = 1

    def visit_FunctionDef(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_For(self, node):
        self.complexity += 5
        self.generic_visit(node)

    def visit_While(self, node):
        self.complexity += 5
        self.generic_visit(node)

    def visit_If(self, node):
        self.complexity += 2
        self.generic_visit(node)

    def visit_Call(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_BinOp(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_UnaryOp(self, node):
        self.complexity += 1
        self.generic_visit(node)

def main():
    transpiler = Transpiler()
    
    input_path = os.path.join(os.path.dirname(__file__), 'input.cpp')
    with open(input_path, 'r') as input_file:
        input_code = input_file.read()

    cpp_code = transpiler.transpile(input_code)

    output_path = os.path.join(os.path.dirname(__file__), 'output.cpp')
    with open(output_path, 'w') as output_file:
        output_file.write(cpp_code)

    print(f"Transpilation complete. Output written to {output_path}")

if __name__ == "__main__":
    main()