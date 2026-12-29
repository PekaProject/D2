local runtime = require("vm.runtime")

-- Hosts providing their own memory backend can run without FFI.
local function new(memory)
    return runtime.new(memory or require("d2.memory"))
end

return {new = new}
