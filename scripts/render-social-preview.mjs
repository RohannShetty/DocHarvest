#!/usr/bin/env node
/** Rasterize the generated social card via the website's locked Sharp package.
 *  Run: npm ci --prefix docs && node scripts/build-brand-kit.mjs &&
 *       node scripts/render-social-preview.mjs
 *  No browser/network/media input; PNGs of the tracked SVGs only.
 */
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
const root=join(dirname(fileURLToPath(import.meta.url)),"..");
const require=createRequire(join(root,"docs/package.json"));
const sharp=require("sharp");
const source=readFileSync(join(root,"docs/public/assets/social-preview.svg"));
const result=await sharp(source).png({compressionLevel:9,adaptiveFiltering:false}).toBuffer({resolveWithObject:true});
if(result.info.width!==1280||result.info.height!==640||result.info.format!=="png")throw new Error("Invalid social raster dimensions");
const sha=(bytes)=>createHash("sha256").update(bytes).digest("hex");
writeFileSync(join(root,"docs/public/assets/og-sheet.png"), result.data);
writeFileSync(join(root,"assets/social-preview.png"), result.data);
const boardSource=readFileSync(join(root,"brand/brand-kit.svg"));
const board=await sharp(boardSource).png({compressionLevel:9,adaptiveFiltering:false}).toBuffer({resolveWithObject:true});
if(board.info.width!==2400||board.info.height!==1800||board.info.format!=="png")throw new Error("Invalid brand kit raster dimensions");
writeFileSync(join(root,"brand/brand-kit.png"),board.data);
const mirrors=[
  {source:"assets/social-preview.svg",artifact:"assets/social-preview.png",source_sha256:sha(readFileSync(join(root,"assets/social-preview.svg"))),artifact_sha256:sha(result.data),width:1280,height:640},
  {source:"brand/brand-kit.svg",artifact:"brand/brand-kit.png",source_sha256:sha(boardSource),artifact_sha256:sha(board.data),width:2400,height:1800}
];
writeFileSync(join(root,"brand/social-preview.json"),JSON.stringify({source:"docs/public/assets/social-preview.svg",artifact:"docs/public/assets/og-sheet.png",source_sha256:sha(source),artifact_sha256:sha(result.data),width:1280,height:640,renderer:"sharp "+sharp.versions.sharp,mirrors},null,2)+"\n");
console.log("render-social-preview: verified social cards and identity board PNG, dimensions and source/artifact hashes");
