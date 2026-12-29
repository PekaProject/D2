local debugger=require("vm.debugger")
local Profile={}
Profile.__index=Profile

function Profile.new(exact)
    return setmetatable({exact=exact,steps=0,ms=0,samples=0,functions={},seed=12345},Profile)
end

function Profile:begin(cpu,grant)
    local top=cpu.stack[cpu.depth]
    self.before,self.func,self.pc=cpu.steps,top.fid,top.pc
    if self.exact then return debugger.grant(cpu,grant) end
    -- Jitter the interval without touching the host's random sequence.
    self.seed=self.seed*16807%2147483647
    local span=self.samples<32 and 1024 or 16384
    return math.min(grant,span+self.seed%(span*2))
end

function Profile:finish(cpu,ms)
    local cost=cpu.steps-self.before
    if cost==0 then return end
    local f=self.functions[self.func]
    if not f then
        f={steps=0,ms=0,samples=0,hits={}}
        self.functions[self.func]=f
    end
    self.ms,self.steps,self.samples=self.ms+ms,self.steps+cost,self.samples+1
    f.ms,f.steps,f.samples=f.ms+ms,f.steps+cost,f.samples+1
    if self.exact then
        for pc=self.pc,self.pc+cost-1 do f.hits[pc]=(f.hits[pc] or 0)+1 end
    else
        f.hits[self.pc]=(f.hits[self.pc] or 0)+cost
    end
end

local function hottest(rows,limit)
    table.sort(rows,function(a,b)
        if a.steps~=b.steps then return a.steps>b.steps end
        return (a.func or a.pc)<(b.func or b.pc)
    end)
    for i=#rows,limit+1,-1 do rows[i]=nil end
    return rows
end

-- Aggregation and symbol lookup happen only on request.
function Profile:report(map,limit)
    local rows={}
    for fid,f in pairs(self.functions) do
        local sym=map and map.functions[fid]
        local lines,index={},{}
        for pc,cost in pairs(f.hits) do
            local source=sym and sym.source[pc]
            local key=source and source:match("^(.+:%d+):%d+$") or pc
            local row=index[key]
            if not row then
                row={pc=pc,source=source,steps=0}
                lines[#lines+1]=row
                index[key]=row
            elseif pc<row.pc then
                row.pc,row.source=pc,source
            end
            row.steps=row.steps+cost
        end
        rows[#rows+1]={func=fid,name=sym and sym.name,steps=f.steps,ms=f.ms,samples=f.samples,
                       percent=f.steps*100/self.steps,lines=hottest(lines,5)}
    end
    return {mode=self.exact and "exact" or "sample",steps=self.steps,ms=self.ms,samples=self.samples,
            functions=hottest(rows,limit or 20)}
end

return Profile
