# Ring passthrough guide (for spark-ds41f 1221)

[日本語](README.md) | English

![Four nodes in a ring. Spark 1 is the head, Spark 2 and 4 are workers, and all three run DeepSeek. Spark 3 is free to use and relays the traffic between Spark 2 and 4](ring.png)

DeepSeek runs on Spark 1 (the head), Spark 2 and Spark 4, and the remaining Spark 3 is free to use. Spark 2 and Spark 4 have no direct cable, so their traffic goes through the network card of Spark 3. The numbers match the example in the steps below. Our test on real hardware used different numbers, but the shape of the connections was the same ([section 11](#11-what-has-and-has-not-been-verified)).

## What you can do

Split four DGX Sparks cabled as a ring into **three nodes for DeepSeek** and **one node you can use freely**.

- **Run the tp3 recipe on a ring:** `tp3-triangle` normally needs three nodes cabled directly to each other. Here it runs with all four nodes still cabled as a ring. No recabling is needed, and you can go back to four nodes
- **Use the remaining node freely:** keep DeepSeek running and use that node for a language model, image generation or other AI, as long as it runs on a DGX Spark and fits in the memory of one node
- **Run different kernels:** keep the three DeepSeek nodes on the 64K kernel and put only the freed node on 4K. Software that does not work well on 64K can run there
- **Keep RDMA on the three nodes:** the two nodes without a direct cable still talk over RDMA, through the network card of the freed node. Forwarding uses almost no CPU or GPU

### Recipes we tested

| Runs on | Recipe | Model | What we checked |
|---|---|---|---|
| The three DeepSeek nodes | [spark-ds41f](https://github.com/christopherowen/spark-ds41f/tree/spark-ds41f-1221), tag `spark-ds41f-1221`, shape `tp3-triangle` | [DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) | Started with the settings in this guide; checked replies and speed |
| The freed node (language model) | [Muse-Glimmer-1.5-30B-NVFP4-SGLang-DGX-Spark](https://github.com/AdrianBinDC/Muse-Glimmer-1.5-30B-NVFP4-SGLang-DGX-Spark) | [Muse-Glimmer-1.5-30B-NVFP4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4) | Measured while running alongside DeepSeek. DeepSeek did not slow down |
| The freed node (image generation) | [ComfyUI v0.37.0](https://github.com/Comfy-Org/ComfyUI/tree/v0.37.0) | [Qwen-Image 2.1](https://huggingface.co/Comfy-Org/Qwen-Image-2.1) (bf16 files) | Generated eight images while DeepSeek was running. The effect on speed was not measured |

We started the language model with `SGLANG_EXTRA_ARGS="--weight-loader-disable-mmap"`. Without it, loading the model stalled on the 64K kernel. The language model and image generation do not fit in the memory of the freed node together, so run one at a time.

## What you can no longer do

- **Use RDMA on the freed node:** you cannot pair it with another Spark over RDMA to split a large model. AI that runs on one node and ordinary networking still work
- **Reboot the freed node whenever you like:** DeepSeek's traffic passes through it, so if it stops, DeepSeek stops too
- **Run as fast as on four nodes:** in the upstream recipe's published numbers, generation for one conversation is about 20% slower, and reading long inputs runs at about half the speed (a rough guide, as the two figures come from different versions)
- **Keep the settings across a reboot:** if you reboot the freed node or either of its neighbours, the settings disappear and you have to apply them again
- **Switch without stopping DeepSeek:** every move between three and four nodes means stopping it first

**Changing the kernel requires a reboot.** Do it before you turn the passthrough on. To go back to four nodes, put all four on the 64K kernel. See [10. Drawbacks and limitations](#10-drawbacks-and-limitations) for details.

## About this guide

This guide lets you keep four DGX Sparks cabled as a ring, **run DeepSeek (spark-ds41f 1221) on three of them, and free the fourth for other work**. No recabling and no reboot is needed.

- **You need this if:** your four nodes are cabled as a switchless ring (1-2-3-4-1) and you want to run on only three of them
- **You do not need this if:** you can cable three nodes directly as a triangle. The public recipe's `tp3-triangle` works as is
- **Read this first:** [10. Drawbacks and limitations](#10-drawbacks-and-limitations). The passthrough node loses RDMA
- **Upstream recipe:** [christopherowen/spark-ds41f](https://github.com/christopherowen/spark-ds41f), tag `spark-ds41f-1221`

## Recommended: let an agent set it up

Port names, addresses and MACs differ in every setup. Rather than typing the commands by hand, have a coding agent (Claude Code, Codex, etc.) that can SSH into all four nodes read this repository and adapt it to your environment. You can paste this request as is.

```text
Read README.en.md and AGENTS.md in https://github.com/mxrwz/spark-ds41f-ring-passthrough
and follow them to set up the passthrough on my four DGX Sparks.

Start read-only and find out:
- the cabling (which port on which node connects to which)
- the port names
- the IP and MAC address of each port
- the current head node

Then show me your proposed pt.env and node list.
Do not change any settings or stop DeepSeek until I approve.
```

[AGENTS.md](AGENTS.md) holds the rules for the agent: what needs your approval, and what it must never touch. Setting this up through an agent from start to finish has not been tested yet. Review what it proposes before you approve it.

If you do it by hand, follow the steps from section 2 in order.

## Safety

This guide changes network settings on running machines, so here is exactly what it does.

- **What it changes:** `sudo` is used only in steps 4 and 8. It changes the addresses of the CX7 ports, pinned destination MACs, forwarding rules and RDMA interfaces. All of these are temporary
- **Included programs:** there are only two. `make-config.py` creates a copy of your local configuration, and `longread-check.py` sends test text to DeepSeek on the head itself (`127.0.0.1:8000`)
- **What it does not do:** it does not send data to outside services, install extra software or register anything to start automatically. Nothing asks you to write down passwords or keys
- **Keep these private:** your filled-in `pt.env` and `*.local.json` contain your own MACs and addresses. Do not share or publish them

Apart from the two diagrams, every file is plain text. Before running anything, read the files yourself or ask your agent to "check for anything dangerous without running it".

## Included files

These have the same content as the code in this guide. Use them instead of copying.

| File | Where it is used |
|---|---|
| `AGENTS.md` | Rules for the agent |
| `pt.env.en.example` | Step 3. Save as `~/pt.env` and fill in your own values (`pt.env.example` is the same file with Japanese comments) |
| `nodes-passthrough.example.json` | Step 6-1. Save as `config/nodes-passthrough.local.json` and fill in your own values |
| `make-config.py` | Step 6-2 |
| `longread-check.py` | Step 7-2 |

## 1. How it works

`tp3-triangle` assumes that all three nodes are directly connected to each other, but in a ring there is no cable between worker 1 and worker 2. So we make the network card (CX7) of the passthrough node send whatever arrives on one side straight out of the other side.

```text
             head
           /      \
    worker 2      worker 1
           \      /
         passthrough
```

This guide refers to the nodes by role, not by number.

| Role | Node in the examples | What it does | `rank` |
|---|---|---|---|
| Head | Spark1 | Where you run the start command. The DeepSeek API also listens here | 0 |
| Worker 1 | Spark2 | Next to the head | 1 |
| Passthrough | Spark3 | **Opposite** the head. Leaves DeepSeek and only passes traffic through | none |
| Worker 2 | Spark4 | The head's other neighbour | 2 |

**The head is decided by configuration.** It is the node with `"head": true` and `"rank": 0` in the node list. Keep the head of your current four-node setup, and use the node opposite it in the ring as the passthrough node. If your head is not Spark1, shift the numbers around the ring accordingly.

```bash
# Find the current head (run in the spark-ds41f folder, on your four-node list)
grep -B4 '"head": true' config/nodes-ring4.local.json
```

What the passthrough does:

1. Worker 1 and worker 2 send traffic meant for each other to the passthrough node's ports (by pinning the destination MAC)
2. The passthrough node's card rewrites the destination MAC to the real peer and sends the packet out of the opposite port (`tc` rules)
3. The passthrough node's own RDMA interfaces are removed so that it does not consume the RDMA traffic itself

Forwarding is done entirely inside the card, so it uses almost no CPU or GPU on the passthrough node.

> **All of these settings are temporary.** They disappear if you reboot worker 1, worker 2 or the passthrough node, or run `netplan apply`; in that case start again from step 4. Merely starting and stopping containers or image generation on the passthrough node does not remove them.

## 2. Before you start

- [ ] 1221 has already run at least once on four nodes (`tp4-ring`), so the model and the image are present on the head and both workers
- [ ] The head and both workers run kernel `7.0.0-1019-nvidia-64k`. The passthrough node can use either a 64K or a 4K kernel
- [ ] You can use `sudo` on worker 1, worker 2 and the passthrough node
- [ ] Each cable shows up as two ports (rail A and rail B), all with MTU 9000 and an IP address
- [ ] All four CX7 ports of the passthrough node support forwarding inside the card. The following command should print `on` on all four lines

```bash
# passthrough node
for d in enp1s0f0np0 enp1s0f1np1 enP2p1s0f0np0 enP2p1s0f1np1; do
  echo "$d mtu=$(cat /sys/class/net/$d/mtu) $(ethtool -k $d | grep hw-tc-offload)"
done
```

**Do not do these**

- Do not run `mstconfig` or `mstflint`, not even to read values. If a CX7 port goes down and comes back up, it can crash the kernel and force you to hold the power button
- Do not run any command from this guide on your home LAN port (such as `enP7s7`)

## 3. Write down your own values

Save the following as `~/pt.env` and **put the same file on worker 1, worker 2 and the passthrough node**. The port names and IPs are examples. Change them to match your cabling.

```bash
# --- Port names ---
W1_A_DEV=enp1s0f1np1      # worker 1: port facing the passthrough node (rail A)
W1_B_DEV=enP2p1s0f1np1    # same (rail B)
W2_A_DEV=enp1s0f0np0      # worker 2: port facing the passthrough node (rail A)
W2_B_DEV=enP2p1s0f0np0    # same (rail B)
P_A_TO1=enp1s0f1np1       # passthrough node: port facing worker 1 (rail A)
P_B_TO1=enP2p1s0f1np1     # same (rail B)
P_A_TO2=enp1s0f0np0       # passthrough node: port facing worker 2 (rail A)
P_B_TO2=enP2p1s0f0np0     # same (rail B)

# --- RDMA device names ---
W1_A_HCA=rocep1s0f1
W1_B_HCA=roceP2p1s0f1
W2_A_HCA=rocep1s0f0
W2_B_HCA=roceP2p1s0f0

# --- Addresses (all /24) ---
W1_A_IP=10.40.1.1         # worker 1: current address, stays the same
W1_B_IP=10.41.1.1
W2_A_OLD=10.40.2.1        # worker 2: current address
W2_B_OLD=10.41.2.1
W2_A_IP=10.40.1.3         # worker 2: new address, a free number in worker 1's subnet
W2_B_IP=10.41.1.3

# --- MACs (find them with the command in step 3) ---
W1_A_MAC=xx:xx:xx:xx:xx:xx
W1_B_MAC=xx:xx:xx:xx:xx:xx
W2_A_MAC=xx:xx:xx:xx:xx:xx
W2_B_MAC=xx:xx:xx:xx:xx:xx
P_A_TO1_MAC=xx:xx:xx:xx:xx:xx
P_B_TO1_MAC=xx:xx:xx:xx:xx:xx
P_A_TO2_MAC=xx:xx:xx:xx:xx:xx
P_B_TO2_MAC=xx:xx:xx:xx:xx:xx
```

To get the MACs and current addresses, run this on worker 1, worker 2 and the passthrough node.

```bash
for d in enp1s0f0np0 enp1s0f1np1 enP2p1s0f0np0 enP2p1s0f1np1; do
  echo "$d $(cat /sys/class/net/$d/address) $(ip -4 -o addr show dev $d | awk '{print $4}')"
done
```

For `W2_A_IP` and `W2_B_IP`, choose numbers that do not collide with those the passthrough node uses (`.2` in the examples). Worker 2 is moved into the same subnets as worker 1 so that the two nodes appear to be directly connected.

## 4. Turn the passthrough on

Run these in order.

### 4-1. Stop DeepSeek (head)

```bash
cd ~/projects/spark-ds41f
bin/spark --cluster-config config/cluster.json --shape tp4-ring cluster stop --apply
```

Check that `spark-ds41f` no longer appears in `docker ps` on any of the four nodes.

### 4-2. Change worker 2's addresses and pin the destination (worker 2)

```bash
. ~/pt.env
sudo ip -4 addr del $W2_A_OLD/24 dev $W2_A_DEV
sudo ip -4 addr add $W2_A_IP/24 dev $W2_A_DEV
sudo ip -4 addr del $W2_B_OLD/24 dev $W2_B_DEV
sudo ip -4 addr add $W2_B_IP/24 dev $W2_B_DEV
sudo ip neigh replace $W1_A_IP lladdr $P_A_TO2_MAC dev $W2_A_DEV nud permanent
sudo ip neigh replace $W1_B_IP lladdr $P_B_TO2_MAC dev $W2_B_DEV nud permanent
```

Always remove the old addresses. Before starting, 1221 checks that each port has exactly one IPv4 address.

### 4-3. Pin the destination (worker 1)

```bash
. ~/pt.env
sudo ip neigh replace $W2_A_IP lladdr $P_A_TO1_MAC dev $W1_A_DEV nud permanent
sudo ip neigh replace $W2_B_IP lladdr $P_B_TO1_MAC dev $W1_B_DEV nud permanent
```

The MAC you pin is **not the peer's. It is the MAC of the passthrough node's port on your side**.

### 4-4. Add the forwarding rules (passthrough node)

```bash
. ~/pt.env
for d in $P_A_TO2 $P_A_TO1 $P_B_TO2 $P_B_TO1; do
  sudo ip link set dev $d promisc off
  sudo tc qdisc add dev $d clsact
done

# relay IN_PORT OUT_PORT SENDER_MAC IN_PORT_MAC PEER_IP PEER_MAC
relay() {
  sudo tc filter add dev $1 ingress protocol ip pref 48100 flower skip_sw \
    src_mac $3 dst_mac $4 dst_ip $5 \
    action pedit ex munge eth dst set $6 pipe action mirred egress redirect dev $2
  sudo tc filter add dev $1 ingress protocol arp pref 48101 flower \
    src_mac $3 dst_mac ff:ff:ff:ff:ff:ff action mirred egress redirect dev $2
  sudo tc filter add dev $1 ingress protocol arp pref 48102 flower \
    dst_mac $6 action mirred egress redirect dev $2
}
relay $P_A_TO1 $P_A_TO2 $W1_A_MAC $P_A_TO1_MAC $W2_A_IP $W2_A_MAC
relay $P_A_TO2 $P_A_TO1 $W2_A_MAC $P_A_TO2_MAC $W1_A_IP $W1_A_MAC
relay $P_B_TO1 $P_B_TO2 $W1_B_MAC $P_B_TO1_MAC $W2_B_IP $W2_B_MAC
relay $P_B_TO2 $P_B_TO1 $W2_B_MAC $P_B_TO2_MAC $W1_B_IP $W1_B_MAC
```

- `skip_sw` means "handle this only inside the card". If the card cannot accept a rule, you get an error instead of a silent fallback to the slow path
- If the `clsact` line prints `File exists`, that port already has other `tc` settings. Look at them with `tc filter show dev <port> ingress`

### 4-5. Remove the RDMA interfaces (passthrough node)

```bash
for a in /sys/bus/auxiliary/devices/mlx5_core.rdma.*; do
  basename $a | sudo tee /sys/bus/auxiliary/drivers/mlx5_ib.rdma/unbind
done
ls /sys/class/infiniband
```

It worked if the last `ls` shows no `roce…` entries at all. **If you forget this step, ping works but DeepSeek's traffic does not get through**, because the passthrough node picks up the RDMA traffic itself.

While they are removed, the passthrough node cannot use RDMA. Ordinary networking is not affected.

## 5. Check the passthrough

Do this before starting DeepSeek.

**(1) Are the rules in the card? (passthrough node)** All four ports must show `in_hw`.

```bash
. ~/pt.env
for d in $P_A_TO2 $P_A_TO1 $P_B_TO2 $P_B_TO1; do
  echo "$d $(tc filter show dev $d ingress pref 48100 | grep -ow in_hw)"
done
```

**(2) Large pings (worker 2)** All 3 replies must come back for both.

```bash
. ~/pt.env
ping -M do -s 8972 -c 3 -I $W2_A_IP $W1_A_IP
ping -M do -s 8972 -c 3 -I $W2_B_IP $W1_B_IP
```

**(3) RDMA (listen on worker 1, send from worker 2)** We got more than 11,000 MB/s.

```bash
# worker 1 first
. ~/pt.env
G=$(show_gids | awk -v d=$W1_A_HCA -v ip=$W1_A_IP '$1==d && $5==ip && $6=="v2"{print $3}')
ib_write_bw -d $W1_A_HCA -x $G -s 2097152 -D 3 -F
```

```bash
# then worker 2
. ~/pt.env
G=$(show_gids | awk -v d=$W2_A_HCA -v ip=$W2_A_IP '$1==d && $5==ip && $6=="v2"{print $3}')
ib_write_bw -d $W2_A_HCA -x $G -s 2097152 -D 3 -F $W1_A_IP
```

Check rail B the same way, replacing `_A_` with `_B_`.

## 6. Create the 1221 configuration (head)

Leave the original `config/cluster.json` alone and make a copy. `*.local.json` is ignored by git, so the recipe itself stays unmodified.

### 6-1. Node list

Save this as `config/nodes-passthrough.local.json`. Change `ssh_user`, `management_ip`, the port names and the subnets to your own values. In `roce_peer_hcas`, list for each peer `rank` the local ports that lead to that peer. `rank` is 0 for the head, 1 for worker 1 and 2 for worker 2. Set `name` to your own node names.

```json
{
  "schema_version": 1,
  "ssh_user": "ubuntu",
  "nodes": [
    {
      "name": "spark1", "rank": 0, "management_ip": "192.0.2.71", "head": true,
      "roce_peer_hcas": {
        "1": ["rocep1s0f0", "roceP2p1s0f0"],
        "2": ["rocep1s0f1", "roceP2p1s0f1"]
      },
      "roce_subnets": {
        "rocep1s0f0": "10.40.0.0/24", "roceP2p1s0f0": "10.41.0.0/24",
        "rocep1s0f1": "10.40.3.0/24", "roceP2p1s0f1": "10.41.3.0/24"
      }
    },
    {
      "name": "spark2", "rank": 1, "management_ip": "192.0.2.72", "head": false,
      "roce_peer_hcas": {
        "0": ["rocep1s0f0", "roceP2p1s0f0"],
        "2": ["rocep1s0f1", "roceP2p1s0f1"]
      },
      "roce_subnets": {
        "rocep1s0f0": "10.40.0.0/24", "roceP2p1s0f0": "10.41.0.0/24",
        "rocep1s0f1": "10.40.1.0/24", "roceP2p1s0f1": "10.41.1.0/24"
      }
    },
    {
      "name": "spark4", "rank": 2, "management_ip": "192.0.2.74", "head": false,
      "roce_peer_hcas": {
        "0": ["rocep1s0f1", "roceP2p1s0f1"],
        "1": ["rocep1s0f0", "roceP2p1s0f0"]
      },
      "roce_subnets": {
        "rocep1s0f0": "10.40.1.0/24", "roceP2p1s0f0": "10.41.1.0/24",
        "rocep1s0f1": "10.40.3.0/24", "roceP2p1s0f1": "10.41.3.0/24"
      }
    }
  ]
}
```

Worker 1 and worker 2 are written as if they were directly connected. The passthrough node does not appear anywhere.

### 6-2. Copy of the 1221 configuration

Save this as `make-config.py` and run it in `~/projects/spark-ds41f`. The argument is the head's `management_ip`.

```python
import json, sys
c = json.load(open("config/cluster.json"))
c["default_shape"] = "tp3-triangle"
c["distributed"]["master_addr"] = sys.argv[1]
c["environment"]["SPARKNET_ROCE_HOST_WAKE"] = "0"
s = c["shapes"]["tp3-triangle"]
s["nodes_config"] = "config/nodes-passthrough.local.json"
s["environment"]["NCCL_IB_ECE_ENABLE"] = "0"
s["sizing"]["max_num_batched_tokens"] = 4192
s["sizing"]["kv_cache_memory_bytes"] = 4194304000
json.dump(c, open("config/cluster-passthrough.local.json", "w"), indent=2, ensure_ascii=False)
```

```bash
python3 make-config.py 192.0.2.71
```

Four settings differ from 1221's own `tp3-triangle`.

| Setting | Value | What happened without the change |
|---|---|---|
| `NCCL_IB_ECE_ENABLE` | `0` | Only the passthrough leg became extremely slow, and generation dropped to 0.5 tokens/s or less (seen on 1214) |
| `SPARKNET_ROCE_HOST_WAKE` | `0` | The two-node communication check timed out (seen on 1214) |
| `max_num_batched_tokens` | `4192` | Startup and short chats looked normal, but inputs longer than about 4,000 tokens were **silently corrupted** |
| `kv_cache_memory_bytes` | `4194304000` | The head ran short of free memory during startup and the safety guard stopped it |

We do not know why a larger `max_num_batched_tokens` corrupts the input. If you raise it above 4192, always repeat the test in step 7-2.

### 6-3. Copy to worker 1 and worker 2

Put the two files in the same place on worker 1 and worker 2.

```bash
for h in spark2 spark4; do      # worker 1 and worker 2
  scp config/cluster-passthrough.local.json config/nodes-passthrough.local.json \
    $h:projects/spark-ds41f/config/
done
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle doctor
```

`doctor` prints `WARN: qualified config drift` for the settings changed above. That is expected. If you see `ERROR`, fix it first.

## 7. Start and verify

### 7-1. Start (head)

```bash
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle \
  cluster start --replace --change-shape           # only shows the plan
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle \
  cluster start --replace --change-shape --apply   # start
```

Startup is complete when `cluster ready` appears. In our setup the first start took about 25 minutes, and later starts about 100 seconds.

> **If you see `rolling back`, the start has failed.** The tool tries to bring the previous four-node setup back automatically, but that cannot work while the passthrough is on, so it waits forever. Press Ctrl+C, clean up with `bin/spark --cluster-config config/cluster.json --shape tp4-ring cluster stop --apply`, and then look for the cause.

### 7-2. Long input test (head)

**Do not skip this.** Short chats and speed can look normal while only long inputs are broken. The test hides three passcodes in texts of different lengths and asks the model to copy them out. The test text is in Japanese because that is the version we verified; you do not need to read it.

```python
import json, random, time, urllib.request
rnd = random.Random(time.time())
WORDS = '倉庫 記録 点検 青い 箱 三番 棚 朝 雨 係員 数えた 運んだ 印 帳面 北側 扉 静か 予定 変更 確認'.split()
bad = 0
for n in (100, 138, 146, 180, 280, 500, 800, 1050):
    res = []
    for _ in range(3):
        codes = [str(rnd.randint(100000, 999999)) for _ in range(3)]
        lines = [f'{i}行目: ' + ' '.join(rnd.choices(WORDS, k=9)) for i in range(n)]
        for name, pos, c in zip('ABC', (0, n // 2, n - 1), codes):
            lines[pos] += f' 合言葉{name}は{c}。'
        text = ('次の記録の中に「合言葉Aは…」「合言葉Bは…」「合言葉Cは…」と書かれた数字があります。他の語に意味はありません。数字を書き写すだけです。\n\n'
                + '\n'.join(lines) + '\n\n合言葉A、B、Cの数字を、カンマ区切りで書き写してください。')
        body = {'model': 'deepseek-v4.1-flash-lite', 'temperature': 0, 'max_tokens': 1000, 'messages': [{'role': 'user', 'content': text}]}
        req = urllib.request.Request('http://127.0.0.1:8000/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=120))
            t = d['choices'][0]['message'].get('content') or ''
            r = ''.join('o' if k in t else 'x' for k in codes)
            res.append((d['usage']['prompt_tokens'], r))
        except Exception as e:
            r = type(e).__name__
            res.append((n, r))
        bad += r != 'ooo'
    print(res, flush=True)
print('合格 PASS' if not bad else f'不合格 FAIL {bad}')
```

Save it as `longread-check.py` and run `python3 longread-check.py`. You are done when the last line says `合格 PASS`.

### 7-3. Expected speed

These are our own results (DeepSeek alone, passthrough node on a 4K kernel). Right after startup the speed is about half of this, so wait about 3 minutes before measuring.

| | Tokens/s |
|---|---|
| Generating text (decode) | 79.0 |
| Reading input (prefill) | 6,932 |

## 8. Going back to four nodes

Undo everything in reverse. First stop whatever is running on the passthrough node.

**(1) Stop the three nodes (head)**

```bash
cd ~/projects/spark-ds41f
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle cluster stop --apply
```

**(2) Remove the rules and restore the RDMA interfaces (passthrough node)**

```bash
. ~/pt.env
for d in $P_A_TO2 $P_A_TO1 $P_B_TO2 $P_B_TO1; do
  for p in 48100 48101 48102; do sudo tc filter del dev $d ingress pref $p; done
  sudo tc qdisc del dev $d clsact
done
for a in /sys/bus/auxiliary/devices/mlx5_core.rdma.*; do
  basename $a | sudo tee /sys/bus/auxiliary/drivers/mlx5_ib.rdma/bind
done
```

Do not run `tc qdisc del` on a port that printed `File exists` in step 4-4. It would also delete the settings that were there before.

**(3) Remove the pinned entries (worker 1)**

```bash
. ~/pt.env
sudo ip neigh del $W2_A_IP dev $W1_A_DEV
sudo ip neigh del $W2_B_IP dev $W1_B_DEV
```

**(4) Remove the pinned entries and restore the addresses (worker 2)**

```bash
. ~/pt.env
sudo ip neigh del $W1_A_IP dev $W2_A_DEV
sudo ip neigh del $W1_B_IP dev $W2_B_DEV
sudo ip -4 addr del $W2_A_IP/24 dev $W2_A_DEV
sudo ip -4 addr add $W2_A_OLD/24 dev $W2_A_DEV
sudo ip -4 addr del $W2_B_IP/24 dev $W2_B_DEV
sudo ip -4 addr add $W2_B_OLD/24 dev $W2_B_DEV
```

**(5) Start on four nodes (head)** Make sure all four nodes are on the 64K kernel first.

```bash
bin/spark --cluster-config config/cluster.json --shape tp4-ring cluster start --replace --change-shape --apply
```

## 9. Troubleshooting

| Symptom | What to check |
|---|---|
| `tc filter add` fails | Is `hw-tc-offload` `on`? (step 2) |
| Not even ping works | The MACs in `pt.env`. Steps 4-2 and 4-3 use the passthrough node's ports; the rewrite target in 4-4 is the real peer |
| Rules show `in_hw` but nothing gets through | Is a passthrough port in promiscuous mode? `ip -d link show dev <port>` should show `promiscuity 0` |
| Ping works but RDMA does not | The passthrough node still has its RDMA interfaces (step 4-5) |
| `ib_write_bw` is fast but generation is extremely slow | Is `NCCL_IB_ECE_ENABLE=0` set? |
| Startup stops with exit code 137 | The value of `kv_cache_memory_bytes`, and free memory on the head |
| Short chats are fine but answers about long texts are wrong | Is `max_num_batched_tokens` 4192? Repeat step 7-2 |
| It worked yesterday but not today | Did worker 1, worker 2 or the passthrough node reboot? Start again from step 4 |

## 10. Drawbacks and limitations

**Only the passthrough node loses RDMA.** The three nodes running DeepSeek keep communicating over RDMA as before.

| Drawback | Details |
|---|---|
| No RDMA on the passthrough node | The RDMA interfaces of all four CX7 ports are removed, so it cannot be paired with another node over RDMA. Single-node inference, image generation and ordinary networking still work |
| Lost on reboot | If worker 1, worker 2 or the passthrough node reboots, start again from step 4. Nothing here restores the settings automatically |
| If the passthrough node stops, so does DeepSeek | Traffic between worker 1 and worker 2 goes through it. Even though the node is "free", you cannot reboot it whenever you like |
| Slower than four nodes | In the upstream recipe's published numbers, one conversation generates 90.0 (four nodes, 1221) versus 71.5 (three nodes, 1209) tokens/s. Reading a 131K input runs at 15,230 versus 7,720 |
| Outside the upstream recipe's qualified configuration | The amount processed at once is reduced from 15,456 to 4,192, and the memory for conversation state from about 4.9 GiB to about 3.9 GiB per node. `doctor` warns about this |
| Switching requires downtime | Moving between the four-node and three-node setups means stopping DeepSeek and swapping addresses and rules |
| Possibly weak under congestion | Forwarding inside the card cannot make the sender wait when things back up. When we measured on 1214, the receiver dropped about 0.0007% of the traffic. Generation was normal, but we have not tested long continuous operation |

There are also methods that pass traffic through while keeping RDMA. They mark the traffic to tell it apart, and the upstream recipe's author has used this in experiments. We tried this once too, but that was before we found `NCCL_IB_ECE_ENABLE=0`, so it was slow, and we have not retried it since.

## 11. What has and has not been verified

- **Ran on real hardware:** these passthrough settings, and the same 1221 configuration as in step 6. We ran them on three nodes on December 23, 2026 and measured the speed. The head was Spark2, worker 1 was Spark3, the passthrough node was Spark4 and worker 2 was Spark1. Only the numbers differ from the examples here; the shape of the connections is the same
- **Not tested yet:** running every command in this document in order from the top, having an agent do the setup from start to finish, starting with Spark1 as the head as in the examples, using a neighbour of the head as the passthrough node, and installing in a different environment
- **Environment we checked:** four DGX Sparks, Ubuntu 24.04, CX7 firmware 28.45.4028, NVIDIA driver 580.178.04. Other versions are untested

## 12. License

This guide and the included files are licensed under the Apache License 2.0. They come with no warranty; use them at your own risk.

[spark-ds41f](https://github.com/christopherowen/spark-ds41f) itself (Apache License 2.0) and the model are not included. Get them from their own sources and follow their terms. This guide was made by an individual. It is not an official document of the spark-ds41f author or of NVIDIA.
