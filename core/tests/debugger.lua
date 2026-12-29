return function(lab)
    local D=require("vm.debugger")
    local Profile=require("vm.profiler")
    local vm=lab.vm
    local bytes=vm.encode({
        {params=0,types="i",result="i",code={{"call",1,2,1},{"ret",1}}},
        {params=0,types="iii",result="i",code={
            {"iconst",1,0},{"iconst",2,65},{"iconst",3,130},{"fill",1,2,3},{"ret",2}}}
    },{ram=130})
    for _,mode in ipairs({"ref","auto"}) do
        local image=vm.prepare(bytes,mode)
        local cpu=image:spawn()
        local p=Profile.new(true)
        local function run(budget)
            local state=cpu:run(p:begin(cpu,budget))
            p:finish(cpu,0)
            return state
        end
        assert(run(1024)=="budget" and cpu.depth==2)
        assert(run(D.grant(cpu,1024,{[2]={[4]=true}}))=="budget")
        local s=D.inspect(cpu)
        assert(not s.bytes and s.stack[1].pc==1 and s.stack[1].resume==2)
        assert(s.stack[2].pc==4 and s.stack[2].regs[2]==65)
        local access=s.stack[2].access
        assert(access.address==0 and access.size==130 and access.write)
        assert(run(1)=="budget" and cpu.progress==64 and cpu:read(63,2)=="A\0")
        while run(1024)=="budget" do end
        local report=p:report()
        assert(cpu.value==65 and cpu:read(0,130)==("A"):rep(130))
        assert(report.steps==cpu.steps and report.steps==9)
        assert(report.functions[1].func==2 and report.functions[1].steps==7)
    end
    lab.record("debugger","stack, exact profile, partial fill")
end
