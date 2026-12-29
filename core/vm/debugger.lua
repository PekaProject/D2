-- Inspect a stopped CPU. No bookkeeping is installed in the execution loop.
local limits=require("vm.isa").limits
local D={}

local function normalize(value)
    return (value:gsub("\\","/"))
end

function D.listing(text)
    local hash=text:match("^# D2IR sha256 (%x+)\r?\n")
    assert(hash and #hash==64,"Expected a d2cc listing with a D2IR digest")
    local map={hash=hash:lower(),functions={}}
    local current,total=nil,0
    for line in text:gmatch("[^\r\n]+") do
        local name=line:match("^(%S.-)   %S+ %d+   %S+ %d+   [id]+ %-> [id] ")
        if name then
            assert(#map.functions<limits.functions and #name>0,"Invalid function in listing")
            current={name=name,ops={},source={}}
            map.functions[#map.functions+1]=current
        elseif line:sub(1,1)~="#" then
            local pc,op=line:match("^%s*(%d+)  ([a-z0-9]+)")
            pc=tonumber(pc)
            total=total+1
            assert(current and pc and pc==#current.ops+1 and pc<=limits.code and total<=limits.total,
                "Invalid instruction in listing")
            current.ops[pc]=op
            local src=line:match("%S    (.+:%d+:%d+)$")
            if src then current.source[pc]=normalize(src) end
        end
    end
    assert(total>0,"Empty listing")
    return map
end

function D.check(image,map,digest)
    assert(map.hash==digest,"Listing belongs to a different D2IR image")
    assert(#map.functions==#image.funcs,"Function count differs from listing")
    for id,f in ipairs(image.funcs) do
        local ops=map.functions[id].ops
        assert(#ops==f.len,"Instruction count differs from listing")
        for pc,ins in ipairs(f.code) do
            assert(ops[pc]==ins[1],"Instruction differs from listing")
        end
    end
    return map
end

local function number(n)
    if n~=n then return "NaN" end
    if n==math.huge then return "Infinity" end
    if n==-math.huge then return "-Infinity" end
    return n
end

function D.location(cpu,map,fid,pc)
    local f=assert(cpu.image.funcs[fid],"No such function")
    local ins=assert(f.code[pc],"No such instruction")
    local sym=map and map.functions[fid]
    local result={func=fid,pc=pc,name=sym and sym.name,source=sym and sym.source[pc],op=table.concat(ins," ")}
    local top=cpu.stack[cpu.depth]
    if top.fid==fid and top.pc==pc then
        local op,r=ins[1],top.r
        local bits=op:match("^loadf?(%d+)") or op:match("^storef?(%d+)")
        if bits then
            result.access={address=r[ins[3]]+ins[4],size=tonumber(bits)/8,write=op:sub(1,1)=="s"}
        elseif op=="move" or op=="fill" then
            result.access={address=r[ins[2]],size=r[ins[4]],write=true,
                           from=op=="move" and r[ins[3]] or nil}
        end
    end
    return result
end

function D.inspect(cpu,map)
    local stack={}
    for i=1,cpu.depth do
        local frame=cpu.stack[i]
        -- Calls leave the return address in the parent frame.
        local site=frame.pc-(i<cpu.depth and 1 or 0)
        local entry=D.location(cpu,map,frame.fid,site)
        if i<cpu.depth then entry.resume=frame.pc end
        local f=cpu.image.funcs[frame.fid]
        entry.regs,entry.types={},f.types
        for j=1,f.n do entry.regs[j]=number(frame.r[j]) end
        stack[i]=entry
    end
    return {status=cpu.status,steps=cpu.steps,ram=cpu.size,progress=cpu.progress,
            value=number(cpu.value),argument=cpu.argument,stack=stack}
end

function D.resolve(image,map,where)
    local id,pos=where:match("^(%d+):(%d+)$")
    if id then
        local fid,pc=tonumber(id),tonumber(pos)
        assert(image.funcs[fid] and image.funcs[fid].code[pc],"Unknown D2IR address")
        return {{func=fid,pc=pc}}
    end
    assert(map,"Load the matching d2cc listing first")
    for fid,f in ipairs(map.functions) do
        if where==f.name then return {{func=fid,pc=1}} end
    end
    local path,line=normalize(where):match("^(.*):(%d+)$")
    assert(path and path~="","Expected a function, file:line or functionID:PC")
    local matches,matched={},nil
    for fid,f in ipairs(map.functions) do
        local previous=false
        for pc=1,#f.ops do
            local name,n=(f.source[pc] or ""):match("^(.*):(%d+):%d+$")
            local hit=n==line and (name==path or name:sub(-#path-1)=="/"..path)
            if hit then
                assert(not matched or matched==name,"Ambiguous filename, use a longer path")
                matched=name
                if not previous or image.funcs[fid].start[pc] then
                    matches[#matches+1]={func=fid,pc=pc}
                end
            end
            previous=hit
        end
    end
    assert(#matches>0,"No instruction at "..where)
    return matches
end

-- A grant ending at a block boundary cannot skip a call, branch or inlined callee.
function D.grant(cpu,limit,points)
    local frame=cpu.stack[cpu.depth]
    local f=cpu.image.funcs[frame.fid]
    local first=frame.pc
    while not f.start[first] do first=first-1 end
    local last=math.min(f.finish[first],frame.pc+limit-1)
    local row=points and points[frame.fid]
    if row then
        for i=frame.pc+1,last do
            if row[i] then return i-frame.pc end
        end
    end
    return last-frame.pc+1
end

return D
