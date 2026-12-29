#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace llvm {
class Module;
}

namespace d2cc {

struct Options {
    uint32_t ram = 1024 * 1024;
    uint32_t stack = 65536;
};

struct Artifact {
    std::vector<uint8_t> bytes;
    std::string listing;
    uint32_t functions = 0;
    uint32_t instructions = 0;
    uint32_t dataEnd = 0;
};

void checkLayout(const llvm::Module& module);

// Rewrites the module in place. Throws std::runtime_error on failure.
Artifact compile(llvm::Module& module, const Options& options = {});

} // namespace d2cc
