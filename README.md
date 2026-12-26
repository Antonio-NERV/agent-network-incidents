# Agent network incidents

**English** · [简体中文](README.zh-CN.md) · [Data](data/) · [Analysis](analyze.py) · [Checks](verify.py)

[v1.0.0](https://github.com/Antonio-NERV/agent-network-incidents/releases/tag/v1.0.0) · [DOI 10.5281/zenodo.25657155](https://doi.org/10.5281/zenodo.25657155) · [Hugging Face](https://huggingface.co/datasets/Antonio-Nerv/agent-network-incidents) · [MIT](LICENSE) · [Cite](CITATION.cff) · [Checksums](SHA256SUMS)

**Was the stream interrupted, the destination unreachable or the whole machine offline?** On one computer a monitor recorded 28 checks without an HTTP response over three minutes. During those same minutes background requests recorded 42 HTTP 200 responses. Different checks can disagree even during a serious interruption.

Network Observatory reconstructed **five selected historical cases (A–E)** and added **one separate stream interruption (F)** for comparison. The six labels identify observation episodes. They do not count independent faults. B and C used one server, D and E another. Only B–E have comparable same-server protocol checks.

![Rounds in which every protocol missed the expected response. B1 had zero, B2 nine, C1 602, D1 23 and E1 17.](windows.svg)

## What the records support

| Case | Observations | What remains unknown |
|---|---|---|
| A · Mixed reachability | In the first three minutes the independent monitor got no HTTP response 28 times. Two rounds of nine checks also failed to finish. Background services still recorded 42 responses with status 200. | Local interception, the selected relay and the path to it cannot be separated. The check sets may share infrastructure. |
| B · Two phases | First, both TCP-based paths returned 204 in 22/22 rounds while the UDP-based path did so in 0/22. Later all three missed in nine consecutive rounds. In an overlapping interval the local relay logged 30 attempts with 502. | Which component caused each phase, or whether the two phases had the same cause. |
| C · Instance alarm | All three checks missed in 602 consecutive rounds. An archived health summary also showed failed instance checks while the underlying host checks remained clear. In a late overlapping interval the machine logged 121 relay attempts with 200. | The trigger and recovery time. The last sample still showed failure. The 27,167 seconds between first and last failed round ends are an observation span. |
| D · Intermittent failure | No protocol passed in 23/31 rounds. The eight other rounds each had exactly one pass. The local gateway replied 246/248 times. | Where along the route the traffic was impaired. Gateway replies cover only the local hop. |
| E · Partial reachability | All three TCP-based paths missed in 23/23 rounds. Hysteria2 returned 204 in six. Local gateway replies were 184/184. All four checks passed in each of the next five sampled rounds. | Whether a switch preserved any active session. The available observations only cover new checks. |
| F · Stream interruption | The three full seconds before the first retry second contained zero routing rows for the tracked destination and one across all destinations. The next three seconds contained three unexpected stream ends and three initial retry markers. | Live socket counts and which streams map to which retries. Counts from the two logs may reflect the same traffic. |

**Evidence grades** describe the basis for each claim. Grade 1 counts are reproducible from the released aggregates. Grade 2 observations, including the instance alarm and longest runs, come from an earlier ordered trace or review summary. The released histograms omit order. Grade 3 explanations remain hypotheses. The cases were selected after inspection. Their frequencies cannot estimate the chance of an outage or rank protocols.

## Reproduce offline

Use Python 3.9+ with the standard library from the project directory. The first command prints JSON. The second verifies the tables, selected counts and chart. The third prints the SVG to standard output. No command accesses a service, reads machine logs or changes the network.

```sh
python3 -B analyze.py
python3 -B verify.py
python3 -B analyze.py --svg
```

### Reading the six tables

Times are local to each case in elapsed seconds. Interval starts are inclusive and stops exclusive. Round endpoints refer to recorded completion times, including both displayed endpoints. Negative offsets precede the reference point. Empty cells are unavailable. A recorded zero is a count.

- [cases.csv](data/cases.csv) identifies the cohort, the observed pattern and an unresolved question. `evidence_group` describes the source structure. `cross` uses multiple types of monitor or service records. `time` aligns log counts by second. Neither implies independent paths.
- [windows.csv](data/windows.csv) contains nine windows. Six were selected in the earlier five-case review (including E0, a reference period). Three add context from the same recordings. B1, B2, C1, D1 and E1 are the five primary windows from four cases. Time zero for each case B–E is the end of its first primary round. B has a gap between phases. `longest_none_rounds` is the reported longest run of rounds in which every protocol missed. Gateway replies and sends are separate local checks.
- [patterns.csv](data/patterns.csv) contains frequency counts of joint outcomes. Each letter stands for one path in the order below. Y means the first HTTPS check returned the expected 204, N a recorded unsuccessful outcome and U an absent result. Checks in a round ran in sequence. E0 has one missing SS2022 result. A round counts as having no passes only when every letter is N.

| Cases | Position 1 | Position 2 | Position 3 | Position 4 |
|---|---|---|---|---|
| B, C | AnyTLS | Hysteria2 | VLESS | — |
| D, E | AnyTLS | Hysteria2 | Shadowsocks 2022 | TrustTunnel |

The JSON field `hy2_pass_given_anytls_miss` gives the number of Hysteria2 passes and the number of rounds with an AnyTLS miss and a known Hysteria2 outcome. It is null without eligible rounds. D1 gives 5/29 and E1 gives 6/23. All protocols in a round used the same server. These are conditional observations of alternatives, with no session migration test.

- [relay.csv](data/relay.csv) uses the same time origins as the protocol windows. It reports selected non-overlapping intervals per case, with gaps. Each row counts machine-wide attempts by log insertion time, including retries. Status columns cover all attempts. A stream with output may still have ended early. `interior_200` retains 200 records after excluding possible left-boundary crossings using reported durations and a one-second margin. In the first E interval, all three 200 records disappear under this check and no stream has recorded output. There is no common request key linking a relay attempt to a protocol check or server.
- [case_a.csv](data/case_a.csv) groups records into ten one-minute bins relative to the start of the affected period. Monitor results, background HTTP responses, wireless sample and send-failure counts, and unfinished checks from separate multi-target rounds have different denominators.
- [contrast.csv](data/contrast.csv) divides the minute containing the initial retry into five intervals. Zero is the start of the second containing that retry. `target_tcp` and `auxiliary_tcp` count routing rows for two destinations included in `all_tcp`. They do not measure simultaneous sockets. Status counts, unexpected stream ends and initial retries can overlap.

## Reuse of earlier material

- B1 and B2 reuse exactly **31 rounds** of the [earlier collection](https://doi.org/10.5281/zenodo.25653143), [protocol table](https://github.com/Antonio-NERV/network-observatory/blob/v1.0.0/studies/failover/protocol.csv) rows numbered 837–858 and 876–884. Round 884 was excluded from that study's main-route subset. Here the case retains the entire affected window. Count those rounds only once across projects.
- F is separate from the [earlier burst incident](https://doi.org/10.5281/zenodo.25651829). That study counted 823 routing rows in three clock seconds, with the last second overlapping an executor failure. F uses three full seconds **before** a stream retry. The anchors and endpoints differ. F cannot show that the earlier burst caused the executor interruption or that a socket limit exists.

**Privacy and provenance.** The release uses relative time and grouped counts. Original logs, request text, addresses, hostnames, route names, credentials and wall-clock timestamps stay private. Rare patterns and links to other public studies can permit matching. This retrospective case series has not been peer reviewed. Network Observatory is the project author name. OpenAI Codex assisted with aggregation, programming, checks, graphics, writing and translation. No new measurements were made.
