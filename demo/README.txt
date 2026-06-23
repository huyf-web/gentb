gentb Demo说明

demo_soc.xlsx可以直接使用Excel或WPS修改。

工作簿包含两个标签页：

1. agent_define
   定义一个APB SVT VIP agent和一个自定义GPIO agent。

2. gpio
   定义GPIO自定义接口的INOUT、NAME、WIDTH。

生成命令：

python gentb.py -i demo/demo_soc.xlsx -n demo/generated_env -d demo/demo_dut.sv --force

已经生成好的环境位于demo/generated_env。

demo中的VHDL用于演示用户维护filelist的流程：
把demo_vhdl_block.vhd放入生成环境的tb/dut目录，
并在sim/filelist/vhdl.f中加入../tb/dut/demo_vhdl_block.vhd。

修改demo_soc.xlsx后，可以再次执行上述命令重新生成。

运行生成环境：

cd demo/generated_env/sim
make com
make run
make verdi