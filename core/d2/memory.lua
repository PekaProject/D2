local ffi = require("ffi")
ffi.cdef[[void *memmove(void *dst, const void *src, size_t count);]]

local Block = {}
Block.__index = Block

-- fill and move use one-based indices. read and write take zero-based addresses.
function Block:fill(start,count,value)
    ffi.fill(self.bytes + start-1,count,value)
end

function Block:move(from,to,count)
    ffi.C.memmove(self.bytes + to-1,self.bytes + from-1,count)
end

local function allocate(size)
    return setmetatable({bytes=ffi.new("uint8_t[?]",size)},Block)
end

local function read(owner,address,count)
    return ffi.string(owner.bytes+address,count)
end

local function write(owner,address,data)
    ffi.copy(owner.bytes+address,data,#data)
end

-- Optional aligned word view and the index of its first word.
local function words(owner)
    if ffi.abi("le") then return ffi.cast("int32_t*",owner.bytes),0 end
end

return {allocate=allocate,read=read,write=write,words=words}
