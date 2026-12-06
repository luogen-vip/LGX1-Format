# LGX1 · 罗根容器格式（开源）

一个**无损、自描述、无专利**的文件容器格式，由 [罗根文件管家](https://github.com/luogen-vip/LuoGenFileManager) 设计与维护。
任何 App、系统、脚本都可以实现读写，不绑定我们的软件。

- 魔数：`4C 47 58 31`（ASCII **LGX1**）
- 后缀：`.lgxi`（图片）`.lgxv`（视频）`.lgxa`（音频）`.lgxd`（文档）`.lgxz`（压缩包）`.lgx`（通用）
- 媒体类型：`application/vnd.luogen.lgx`
- 规范全文：[SPEC.md](SPEC.md)
- 参考实现：[reference/lgx.py](reference/lgx.py)（纯标准库，pack / unpack / info 三个命令）

## 为什么存在

普通用户手里最常见的问题是「后缀被改掉了」「后缀根本没有」「平台不认这个后缀」。
LGX1 把原文件**一个字节都不改**地装进容器，并在头部用 JSON 写明它本来是什么：

```
LGX1 | 头部长度(4B) | 头部JSON | 负载(原字节 或 raw-deflate)
```

所以：

- 不会因为换壳掉画质、掉音质（没有二次编码）
- 换设备、换 App 也读得出来（不依赖后缀猜）
- 可选 SHA-256，传输后能验完整性

## 三分钟上手

```bash
# 打包（kind 可为 image/video/audio/document/archive/other）
python3 reference/lgx.py pack cat.jpg cat.lgxi image

# 查看头部
python3 reference/lgx.py info cat.lgxi

# 还原
python3 reference/lgx.py unpack cat.lgxi ./out
```

最小读取逻辑（任何语言）：

1. 读 4 字节，等于 `LGX1` 就是本格式；
2. 读 4 字节小端整数 H，再读 H 字节 UTF-8 JSON；
3. 看 `codec`：`store` 直接复制负载；`deflate` 用 raw deflate（wbits = -15）解压；
4. 按 `name` 落盘，若 `sha256` 非空则校验。

## 关于后缀命名

最初想用三字母家族（`lgp` 图片、`lgo` 视频、`lga` 音频、`lgt` 文档、`lgz` 压缩包），核对后确认**全部已被占用**：

| 想用 | 实际被谁占用 |
| --- | --- |
| `.lgp` | Square Enix《最终幻想 7/8》媒体存档、罗技 G 系列配置、部分 3D 打印驱动 |
| `.lgo` | LightWave 3D 游戏对象、MSWLogo / UCBLogo 源码、Windows Logo 驱动 |
| `.lgm` | Windows 98/ME 应用程序日志 |
| `.lgt` | Logtalk 源代码（GitHub Linguist 官方登记） |
| `.lgz` | 已有的 gzip 变体工具 |

所以最终采用「**lgx 家族 + 类别后缀**」：既保留 LG 前缀的记忆点，又不会撞任何既有格式或注册项。
解析端永远以魔数为准，后缀只作提示，因此未来加 `.lgxb`（书籍）这类新类别也不会破坏兼容。

## 兼容性承诺

- 未知头部字段必须忽略（向前兼容）
- 头部长度上限 64KB
- 解包文件名必须清洗，禁止 `../` 目录穿越
- 容器可以承载任意字节，实现方需自行决定解包后的安全策略（不自动执行等）

## 许可

Apache License 2.0。可商用、可修改、可再发布，无需授权，无需署名到产品界面（保留 LICENSE 即可）。
