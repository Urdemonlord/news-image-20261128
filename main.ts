// news-image-20261128 entry program (Node 22, standard library only).
//
// The entry image lives beside this file as entry.png. This program copies it
// byte for byte to the output directory the grader reads (/output, or
// MAKEFUN_OUTPUT_DIR when set for a local run):
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
//
// The judge sees exactly the bytes copied, so what you see in entry.png is
// what gets judged. Before copying, the program measures the image against
// the gate's limits (1 MiB, 1024 by 1024) and prints any breach to stderr;
// the gate itself still makes the final call.

import { copyFileSync } from "node:fs";
import { closeSync, fstatSync, openSync, readSync } from "node:fs";
import { join } from "node:path";

const picture = new URL("./entry.png", import.meta.url);
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
copyFileSync(picture, join(outDir, "entry.png"));

for (const line of gateProblems(picture, { maxBytes: 1048576, maxWidth: 1024, maxHeight: 1024 })) {
  console.error(line);
}

// ---- gate limits, checked locally so a breach shows up before submit ----

/** Limits the picture must stay inside, in bytes and pixels. */
type Limits = { maxBytes: number; maxWidth: number; maxHeight: number };

/**
 * Every gate limit the picture at `file` breaks, one line per breach under a
 * line naming the picture. Empty when the picture is within all limits.
 * Reads at most the first 4 MiB, the same head the gate looks at.
 */
function gateProblems(file: URL, limits: Limits): string[] {
  const fd = openSync(file, "r");
  let bytes: number;
  let head: Buffer;
  try {
    bytes = fstatSync(fd).size;
    head = Buffer.alloc(Math.min(bytes, 4 * 1024 * 1024));
    head = head.subarray(0, readSync(fd, head, 0, head.length, 0));
  } finally {
    closeSync(fd);
  }
  const name = file.pathname.slice(file.pathname.lastIndexOf("/") + 1);
  const size = readPictureSize(head);
  const pretty = (v: number): string => v.toLocaleString("en-US");
  const found: string[] = [];
  if (bytes > limits.maxBytes) {
    found.push(`picture cap: ${name} is ${pretty(bytes)} bytes (max ${pretty(limits.maxBytes)})`);
  }
  if (size === null) {
    found.push(`picture: ${name} is neither a PNG nor a JPEG whose size can be read (by its first bytes, whatever its name says)`);
  } else if (size.width > limits.maxWidth || size.height > limits.maxHeight) {
    found.push(`picture cap: ${name} is ${size.width}x${size.height} pixels (max ${limits.maxWidth}x${limits.maxHeight})`);
  } else if (size.width < 1 || size.height < 1) {
    found.push(`picture cap: ${name} is ${size.width}x${size.height} pixels (min 1x1)`);
  }
  if (found.length === 0) return [];
  const facts = size === null ? `${pretty(bytes)} bytes` : `${pretty(bytes)} bytes, ${size.width}x${size.height} pixels`;
  const count = found.length === 1 ? "1 reason" : `${found.length} reasons`;
  return [`main.ts: copied ${name} (${facts}), but the gate refuses it (${count}):`, ...found.map((line) => `  ${line}`)];
}

/**
 * Width and height of a PNG (from its IHDR) or a JPEG (from its first frame
 * header), read from the file's first bytes. Null when the bytes are neither.
 */
function readPictureSize(b: Uint8Array): { width: number; height: number } | null {
  const u16 = (at: number): number => (b[at]! << 8) | b[at + 1]!;
  const u32 = (at: number): number => ((b[at]! << 24) | (b[at + 1]! << 16) | (b[at + 2]! << 8) | b[at + 3]!) >>> 0;
  const pngMagic = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (b.length >= 24 && pngMagic.every((v, i) => b[i] === v) && String.fromCharCode(...b.subarray(12, 16)) === "IHDR") {
    return { width: u32(16), height: u32(20) };
  }
  if (b.length < 3 || b[0] !== 0xff || b[1] !== 0xd8 || b[2] !== 0xff) return null;
  // A JPEG: walk its segments to the first frame header (SOF0-SOF15 except
  // DHT, JPG and DAC), which carries height then width.
  let at = 2;
  while (at + 9 <= b.length && b[at] === 0xff) {
    const m = b[at + 1]!;
    if (m === 0xff) at += 1;
    else if (m === 0x01 || (m >= 0xd0 && m <= 0xd8)) at += 2;
    else if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) {
      return { width: u16(at + 7), height: u16(at + 5) };
    } else if (m === 0xd9 || m === 0xda) return null;
    else at += 2 + u16(at + 2);
  }
  return null;
}
