// Copies results and the dataset into public/data and writes a manifest the app reads at startup.
import { copyFileSync, existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const out = join(root, "dashboard", "public", "data");
rmSync(out, { recursive: true, force: true });
mkdirSync(join(out, "smoke"), { recursive: true });

const jsonIn = (dir) =>
  existsSync(dir) ? readdirSync(dir).filter((f) => f.endsWith(".json") && f !== "schema.json") : [];
const copy = (from, to) => copyFileSync(from, join(out, to));

const results = jsonIn(join(root, "results"));
results.forEach((f) => copy(join(root, "results", f), f));
const smoke = jsonIn(join(root, "results", "smoke"));
smoke.forEach((f) => copy(join(root, "results", "smoke", f), join("smoke", f)));
// .txt because static hosts (and the artifact viewer) refuse unknown types such as .jsonl
const splits = ["train", "val", "test", "handcrafted"];
splits.forEach((s) => copy(join(root, "data", `${s}.jsonl`), `${s}.jsonl.txt`));
const dataset = splits.map((s) => `${s}.jsonl.txt`);

const manifest = { results, smoke: smoke.map((f) => `smoke/${f}`), dataset };
writeFileSync(join(out, "manifest.json"), JSON.stringify(manifest, null, 1));
console.log(
  `prebuild: ${results.length} results, ${smoke.length} smoke files, ${dataset.length} dataset files`,
);
