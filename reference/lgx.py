#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LGX1 参考实现（Pack / Unpack / Verify），只依赖 Python 标准库。

用法：
  python3 lgx.py pack   输入文件 输出文件 [image|video|audio|document|archive|other]
  python3 lgx.py unpack 输入.lgxi 输出目录
  python3 lgx.py info   输入.lgxi

规范见 ../SPEC.md。设计原则：负载就是原始字节，绝不二次编码。
"""
import base64
import hashlib
import io
import json
import os
import sys
import time
import zlib

MAGIC = b"LGX1"


def pack(src_path, out_path, kind="other"):
    size = os.path.getsize(src_path)
    name = os.path.basename(src_path)
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    digest = ""
    if size <= 64 * 1024 * 1024:
        h = hashlib.sha256()
        with open(src_path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        digest = h.hexdigest()

    with open(src_path, "rb") as f:
        sample = f.read(4096)
    textish = size <= 4 * 1024 * 1024 and _looks_text(sample)
    codec = "deflate" if textish else "store"

    header = {
        "v": 1,
        "kind": kind,
        "name": name,
        "ext": ext,
        "mime": "",
        "codec": codec,
        "size": size,
        "sha256": digest,
        "created": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
    }
    hb = json.dumps(header, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    with open(out_path, "wb") as out:
        out.write(MAGIC)
        out.write(len(hb).to_bytes(4, "little"))
        out.write(hb)
        if codec == "deflate":
            c = zlib.compressobj(1, zlib.DEFLATED, -15)
            with open(src_path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 16), b""):
                    out.write(c.compress(chunk))
            out.write(c.flush())
        else:
            with open(src_path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    out.write(chunk)
    return header


def read_header(path):
    with open(path, "rb") as f:
        if f.read(4) != MAGIC:
            raise ValueError("不是 LGX1 文件")
        hlen = int.from_bytes(f.read(4), "little")
        if not 0 < hlen <= 65536:
            raise ValueError("头部长度非法：%d" % hlen)
        return json.loads(f.read(hlen).decode("utf-8")), 8 + hlen


def unpack(src_path, out_dir):
    header, offset = read_header(src_path)
    name = _safe_name(header.get("name") or "restored.bin")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, name)
    with open(src_path, "rb") as f:
        f.seek(offset)
        with open(dst, "wb") as out:
            if header.get("codec") == "deflate":
                d = zlib.decompressobj(-15)
                for chunk in iter(lambda: f.read(1 << 16), b""):
                    out.write(d.decompress(chunk))
                out.write(d.flush())
            else:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    out.write(chunk)
    if header.get("sha256"):
        h = hashlib.sha256()
        with open(dst, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != header["sha256"]:
            raise ValueError("SHA-256 不一致：内容被修改或损坏")
    return dst


def _safe_name(name):
    name = name.replace("\\", "/").split("/")[-1].replace("..", "_")
    return name or "restored.bin"


def _looks_text(sample):
    # 与 App 内一致：UTF-8 BOM / 合法 UTF-8 多字节 / 可打印 ASCII 占比
    if not sample:
        return True
    if sample.startswith(b"\xef\xbb\xbf"):
        return True
    try:
        sample[:4096].decode("utf-8")
        return True
    except UnicodeDecodeError:
        pass
    printable = sum(1 for b in sample if b in (9, 10, 13) or 32 <= b < 127)
    return printable / len(sample) > 0.95


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    if cmd == "pack":
        kind = sys.argv[4] if len(sys.argv) > 4 else "other"
        h = pack(sys.argv[2], sys.argv[3], kind)
        print("已打包：%s（kind=%s, codec=%s, %d 字节）" % (sys.argv[3], h["kind"], h["codec"], h["size"]))
    elif cmd == "unpack":
        print("已还原：%s" % unpack(sys.argv[2], sys.argv[3]))
    elif cmd == "info":
        h, off = read_header(sys.argv[2])
        print(json.dumps(h, ensure_ascii=False, indent=2))
        print("负载起始偏移：%d" % off)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
