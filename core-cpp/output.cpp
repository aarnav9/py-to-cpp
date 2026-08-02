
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

int dpndnt(int n, int k);
int innt(int n, int k);

int dpndnt(int n, int k) {
return n * k;
}

int innt(int n, int k) {
int x = n + 1;
    return dpndnt(x, k);
}

int main() {
    FunctionExecutor executor;

    int n = 0;  // Initialize with a default value
    int k = 0;  // Initialize with a default value

    executor.addFunction("dpndnt", [&]() { auto result = dpndnt(n, k); std::cout << "dpndnt result: " << result << std::endl; }, {"innt"}, false);
    executor.addFunction("innt", [&]() { auto result = innt(n, k); std::cout << "innt result: " << result << std::endl; }, {}, false);

    executor.setFunctionGroups([['dpndnt', 'innt']]);

    auto start = std::chrono::high_resolution_clock::now();
    executor.executeAll();
    auto end = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double, std::milli> elapsed = end - start;
    std::cout << "Execution time: " << elapsed.count() << " ms\n";
    return 0;
}
