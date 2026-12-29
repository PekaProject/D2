package.path="core/?.lua;"..package.path
local lab={
    vm=require("d2").new(), reference=require("vm.reference"),
    round=tonumber(os.getenv("D2_ROUND")) or 1, time=os.clock
}
function lab.record(...) print("D2_OK",...) end
function lab.read(name)
    local f=assert(io.open("build/"..name,"rb"))
    local data=f:read("*a")
    f:close()
    return data
end

for _,name in ipairs(arg) do
    assert(name:match("^[a-z_]+$"))
    require("core.tests."..name)(lab)
end
