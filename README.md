# SOC UVM Verification Environment Generator

本目录提供 gentb.py，用于根据 xlsx 文件自动生成 SOC UVM 验证环境。

快速使用：

```sh
python gentb.py -i spec.xlsx -n autotb
python gentb.py -i spec.xlsx -n autotb -d rtl/soc_top.sv
```

进入生成目录后执行：

```sh
cd autotb/sim
make com
make run
make verdi
```

常用开关：

```sh
make com cov=on xprop=on
make run seed=123 fsdb=on cov=on
make verdi fsdb=on
```

说明文档：

- [脚本操作指南](docs/gentb操作指南.txt)
- [环境结构说明](docs/环境结构说明.txt)

生成目录约定：

```text
env       UVM环境结构
output    仿真输出，包含cov、csrc、log、wave
ral       寄存器模型目录
sim       仿真目录，包含filelist
tb        testbench顶层、接口、DUT拷贝和package
tc        测试用例目录
```

AXI、AHB、APB通过DesignWare SVT AMBA VIP集成，不生成自研协议agent。
默认VIP路径为：

```text
$(DESIGNWARE_HOME)/vip/svt/amba_svt/V-2023.09/sverilog/include
```
## Demo

可直接修改的示例工作簿：`demo/demo_soc.xlsx`。

```sh
python gentb.py -i demo/demo_soc.xlsx -n demo/generated_env -d demo/demo_dut.sv --force
```

已生成的示例环境位于 `demo/generated_env`。


生成demo后请进入 demo/generated_env/sim 执行make命令。
VHDL混合编译由用户维护生成环境中的sim/filelist/vhdl.f；额外RTL维护在sim/filelist/rtl.f。make com会先执行VHDL编译阶段。
