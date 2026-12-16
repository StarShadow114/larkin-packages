# Larkin Packages (LMM registry)

Official package registry for the **Larkin Module Manager (`lmm`)**.
Every package is a single `.lm` archive (wheel-like ZIP) listed in
[`index.json`](index.json) and stored under `packages/<name>/`.

This repository is the default registry compiled into `lmm`:

```text
https://raw.githubusercontent.com/StarShadow114/larkin-packages/main
```

## For users

Add a package to `project.yml` (recommended: pin an exact version):

```yaml
packages:
  mathx: "1.0.0"
```

Then build as usual — missing packages are downloaded and installed into
`.larkin-venv/` automatically:

```bash
larkin run .
# or explicitly
larkin lmm install
larkin lmm add mathx@1.0.0
larkin lmm search math
larkin lmm info mathx
```

Import packages by their namespace: `import mathx`, `import mathx::text`,
`import { Shape } from mathx::shapes`.

## For publishers — anyone can upload

Package versions are **immutable**: publish `1.0.0` once, then bump the version
for changes.

### Option A — `lmm publish` (opens a pull request)

```bash
# from your package project (project.yml + src/mod.lk ...)
larkin lmm pack .                      # writes dist/<name>-<version>.lm
GITHUB_TOKEN=... larkin lmm publish .  # forks, commits, opens a PR
```

`lmm publish` needs a GitHub token with `public_repo` (classic) or
`Contents: read/write` + `Pull requests: read/write` (fine-grained). Without a
token you can still use `--dry-run` to print the planned changes.

### Option B — manual pull request

1. Fork this repository and create a branch.
2. Put the archive at `packages/<name>/<name>-<version>.lm`.
3. Add an entry to `index.json` with its SHA-256:

   ```bash
   sha256sum packages/mathx/mathx-1.0.0.lm
   ```

   ```json
   {
     "format": "larkin-index",
     "format_version": 1,
     "packages": {
       "mathx": {
         "description": "Small math helpers",
         "versions": {
           "1.0.0": {
             "file": "packages/mathx/mathx-1.0.0.lm",
             "sha256": "<hex digest>",
             "dependencies": {},
             "description": "Small math helpers",
             "authors": ["Your Name"],
             "larkin": "0.2.4"
           }
         }
       }
     }
   }
   ```

4. Open a pull request. CI runs `scripts/validate_registry.py` to check the
   index, file paths, checksums and the `.lm` manifest. A maintainer reviews and
   merges; the package is then available to everyone.

Please do not modify or delete existing versions; add a new version instead.
Keep packages small, source-only and free of secrets. Packages are trusted
source code: users run whatever the package contains, so review before
installing.

## Repository layout

```text
index.json                         package index (format: larkin-index v1)
packages/<name>/<name>-<version>.lm
scripts/validate_registry.py       CI validation script
.github/workflows/validate.yml     runs the validation on PRs
```

`index.json` fields per version: `file` (relative path, usually
`packages/<name>/<name>-<version>.lm`), `sha256` (required), `dependencies`
(map of package name to exact version or `*`), optional `description`,
`authors`, `larkin` (minimum/current compiler version).

`.lm` layout: `larkin-package.json` manifest (`format: "larkin-lm"`,
`format_version: 1`, `name`, `version`, `description`, `authors`, `larkin`,
`dependencies`, `files`) plus `src/**/*.lk` and `src/**/*.lki`, optionally
`README.md` and `LICENSE`. No other entries are allowed.

## Local and private registries

A registry can also be a local directory, a `file://` URL or any HTTP server
serving the same layout. Point project `lmm.registry` (or `--registry`) at it:

```yaml
lmm:
  registry: /path/to/registry
```

See the Larkin documentation `docs/en/lmm.md` / `docs/zh/lmm.md` for the full
format, resolution rules and CLI reference.

---

# Larkin 包仓库（LMM 注册表）

这是 Larkin 包管理器 `lmm` 的官方包仓库。每个包是一个 `.lm` 归档（类似 wheel
的 ZIP），登记在 [`index.json`](index.json) 中，并存放在 `packages/<name>/`。

- **使用**：在 `project.yml` 的 `packages:` 里写入包名和版本，构建时缺失的包会自动
  下载安装到 `.larkin-venv/`；也可以用 `larkin lmm install/add/search/info`。
- **上传**：任何人都可以提交 PR。推荐用 `larkin lmm publish .`（自动 fork、提交并
  创建 PR，需要 `GITHUB_TOKEN`）；也可以手动在 `packages/<name>/` 放入 `.lm` 并更新
  `index.json` 的 `file`、`sha256`、`dependencies` 等字段。
- **不可变版本**：已发布的版本不要覆盖，修改请发布新版本。
- **安全提示**：包是受信任的源码，用户会运行其中的代码，请审核后再安装。

详细格式与命令见 Larkin 文档 `docs/en/lmm.md` / `docs/zh/lmm.md`。
