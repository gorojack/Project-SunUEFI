# Erhai 产品静态输入

这里保存一加平板 2 Pro（`erhai`，OPD2413，SM8750P）运行时加载的 16 个 Foundation 原厂 PE/DEPEX、1 个早期 DXE 驱动 EnvDxeEnhanced、清理后的板级 DTB，以及从 `xbl_config_a` 提取的配置 DTB。manifest 使用相对路径、长度和 SHA256，保留原始来源。

## 来源

| 输入 | 来源 | SHA256 |
| --- | --- | --- |
| `native/*`、`early-dxe/` | 设备 `/dev/block/by-name/uefi_a`（5,242,880 字节） | `ca72c899177c54a6fa2876d65c9881ba1cbb4ef3dd3afcd584e33ec1194e2dac` |
| `dtb/erhai.dtb` | 设备 `/sys/firmware/fdt` 快照，去掉 `/chosen` 的 `bootargs`、`kaslr-seed`、`linux,initrd-end`、`linux,initrd-start` | 清理前 `f351971497a5d52cd8e23400b9c0e94e5ca53e9083a0e541526ae2041b7bb813` |
| `dtb/xbl-config.dtb` | `xbl_config_a` 里含 `qcom,uefimem` 的 FDT（153,855 字节） | `a5c4cb68e48c14f5bdbe45f14fe38154ab3c2a99f0464c9185026733976d725d` |

`uefi_a` 是 ELF，入口 `0xA7000000`；外层 2.78 MiB FV 里有一个压缩 FV 映像，解压后是 4.24 MiB 内层 FV。解包用 `uefi-firmware-parser`（`uefi_firmware` 1.17，MIT），命令：

```sh
uefi-firmware-parser -b -q -e -o <out> uefi_a.img
```

`native/` 只保留产品真正加载的 16 个 PE 和它们的 DEPEX，不包含 `DisplayDxe`、`UFSDxe` 这类由 SunUEFI 自己实现的驱动。

## 校验

```sh
python3 tools/piano_vendor_inputs.py --device erhai
```

校验通过输出 `FIXED_VENDOR_INPUTS_VERIFIED_NOT_RUNTIME_AUTHORITY`，并报告 16 个驱动、34 个文件和总字节数。校验是主机端的来源检查，不表示对设备有写入权限。

## 不包含

GPT 快照、整份固件采集、日志、个人路径和运行时 seed。板级 DTB 只移除 root/chosen 的启动快照字段，硬件节点和保留区不变；它不能证明每个硬件/SKU 版本适用，也不能授予实时内存所有权。

原厂二进制与派生材料的公开分发许可尚未完成核对；本目录不声明已经取得开放二进制的许可。
