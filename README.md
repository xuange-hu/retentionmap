# retentionmap


[![ci](https://github.com/xuange-hu/retentionmap/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/xuange-hu/retentionmap/actions/workflows/ci.yml) [![v1](https://img.shields.io/badge/tag-v1-blue)](https://github.com/xuange-hu/retentionmap/releases/tag/v1)

**同一类客户数据在 Web 只存 1 年、在备份系统却存 10 年。retentionmap 做跨系统留存对账,找出策略断层与法律保留矛盾。** 零依赖 Python 3.10+；text/json 双出口共用同一份 Report；每条结论带可复核证据。

## 三步跑通

```bash
cd retentionmap
python -m pip install "retentionmap @ git+https://github.com/xuange-hu/retentionmap@v1"
python -m retentionmap --policies config/policies.json
python -m retentionmap --policies config/policies.json --format json
python -m retentionmap --policies config/policies.json --fail-on critical
```

第一条命令输出：

```text
retentionmap report
  scanned   : 4
  findings  : 3
  [critical] RM001 policies.json:1 conflicting retention across systems
             evidence: data_type=customer spread=3650d systems=['analytics', 'backup', 'web']
  [high    ] RM003 policies.json:3 legal hold with immediate deletion
             evidence: system=backup data_type=customer legal_hold=true retention=0
  [medium  ] RM004 policies.json:4 data type missing in some systems
             evidence: data_type=session missing_systems=['analytics', 'backup']
```

## 规则表

| ID | 严重度 | 判据 |
|---|---|---|
| RM001 | critical | same data type has a retention spread greater than one year |
| RM002 | high | data is kept over ten years with no legal hold justification |
| RM003 | high | policy declares legal hold and zero-day retention simultaneously |
| RM004 | medium | a declared data type has no retention policy in other systems |

## 设计要点

- The longest retention wins for risk purposes, so a spread is reported rather than an average.
- Legal hold is explicit and boolean; a silent assumption is never used to excuse a decade-long window.
- Coverage is computed per data type against the full system set, exposing silent gaps between systems.

## 输出契约

- 零命中必须写 note，明确「未命中 ≠ 安全」。
- 解析失败写 errors，不静默跳过。
- text/json 只消费同一个 Report，格式化阶段禁止二次筛选。
- `--fail-on` 控制 findings 退出码；`none` 对 findings 恒为 0；解析或 I/O 错误固定退出 2。

## 热点交叉

2026 热点：harvest-now 风险让「最长的那个留存期」决定真实暴露窗口。ttlbreach/ttllens 只看单系统,retentionmap 补跨系统一致性这一层。

## 许可

MIT — xuange-hu
