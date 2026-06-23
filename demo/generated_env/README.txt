    生成SOC UVM验证环境说明

    已生成DUT例化，module=demo_dut，文件=tb/dut/demo_dut.sv

    常用命令

    cd sim
    make com
    make run
    make verdi

    常用开关

    make com cov=on xprop=on fsdb=on
    make run seed=123 cov=on fsdb=on
    make verdi fsdb=on seed=123

    agent列表

    apb_cfg: number=1, type=master, protocol=APB, vip=yes, reg_type=1, to_rm=0, to_sb=1
gpio: number=1, type=slave, protocol=GPIO, vip=custom, reg_type=0, to_rm=1, to_sb=1


SVT VIP集成

AXI/AHB/APB通过Synopsys DesignWare SVT AMBA VIP集成，不生成自研协议agent。
默认路径为：$(DESIGNWARE_HOME)/vip/svt/amba_svt/V-2023.09/sverilog/include
实际使用的VIP package如下：
APB: $(AMBA_SVT_INC)/svt_apb.uvm.pkg, import svt_apb_uvm_pkg::*

    目录结构

    env：UVM环境结构
    output：仿真输出，包含cov、csrc、log、wave
    ral：寄存器模型目录
    sim：仿真目录，包含小写makefile和filelist
    tb：顶层testbench、接口、DUT拷贝和package
    tc：测试用例
