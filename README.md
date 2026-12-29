# 素通し手順書(spark-ds41f 1221 対応)

日本語 | [English](README.en.md)

![4台のリング接続。Spark 1 が親機、Spark 2 と 4 が子機で DeepSeek を動かし、Spark 2 と 4 の間の通信を、自由に使える Spark 3 が中継する](ring.ja.png)

Spark 1(親機)、Spark 2、Spark 4 の3台で DeepSeek を動かし、残った Spark 3 を自由に使う構成です。直接つながっていない Spark 2 と Spark 4 の通信は、Spark 3 のネットワークカードの中を通ります。番号は、このあとの手順の例と同じです。実機で確かめた時は番号が違いましたが、つなぎ方の形は同じです([11章](#11-この手順書の確かめ具合))。

## できること

輪につないだ DGX Spark 4台を、**DeepSeek 用の3台**と**自由に使える1台**に分けられます。

- **tp3 のレシピを、リング接続のまま動かせる:** 本来は3台を互いに直結して使う `tp3-triangle` を、4台を輪につないだまま動かせます。ケーブルの差し替えは要らず、4台構成にも戻せます
- **残った1台を自由に使える:** DeepSeek を動かしたまま、言語モデルや画像生成などに使えます。1台のメモリに収まり、DGX Spark で動くものが対象です
- **カーネルを分けられる:** DeepSeek の3台は64Kのまま、空いた1台だけ4Kにできます。64Kではうまく動かないソフトも、その1台で使えます
- **3台は RDMA のまま:** 直接つながっていない2台の間も、空いた1台のネットワークカードの中を通して RDMA で通信します。中継に CPU と GPU はほとんど使いません

### 動作確認したレシピ

| 動かす台 | レシピ | モデル | 確認したこと |
|---|---|---|---|
| DeepSeek の3台 | [spark-ds41f](https://github.com/christopherowen/spark-ds41f/tree/spark-ds41f-1221) のタグ `spark-ds41f-1221`、構成は `tp3-triangle` | [DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) | この手順書の設定を加えて起動し、応答と速さを確認 |
| 空いた1台(言語モデル) | [Muse-Glimmer-1.5-30B-NVFP4-SGLang-DGX-Spark](https://github.com/AdrianBinDC/Muse-Glimmer-1.5-30B-NVFP4-SGLang-DGX-Spark) | [Muse-Glimmer-1.5-30B-NVFP4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4) | DeepSeek と同時に動かして速さを測定。DeepSeek の速さは落ちなかった |
| 空いた1台(画像生成) | [ComfyUI v0.37.0](https://github.com/Comfy-Org/ComfyUI/tree/v0.37.0) | [Qwen-Image 2.1](https://huggingface.co/Comfy-Org/Qwen-Image-2.1)(bf16 版) | DeepSeek を動かしたまま画像を8枚生成。速さへの影響は測っていない |

言語モデルは、起動に `SGLANG_EXTRA_ARGS="--weight-loader-disable-mmap"` を付けて確認しました。付けないと、64Kカーネルではモデルの読み込みが途中で止まりました。言語モデルと画像生成は、メモリが足りないため、空いた1台で同時には動かせません。

## できなくなること

- **空いた1台で RDMA を使うこと:** ほかの Spark と RDMA で組ませて、大きなモデルを分けて動かす使い方はできません。1台で動く AI と、普通のネットワークは使えます
- **空いた1台を自由に再起動すること:** DeepSeek の通信がそこを通るので、止めると DeepSeek も止まります
- **4台の時と同じ速さで動かすこと:** 元のレシピの公表値では、1会話の生成は約2割遅く、長い文章の読み込みは約半分の速さです(版が違う値どうしの目安)
- **再起動後も設定を残すこと:** 空いた1台か、その両隣の台を再起動すると設定が消え、入れ直しが要ります
- **DeepSeek を止めずに切り替えること:** 3台構成と4台構成を行き来するたびに、いったん止めます

**カーネルを替えるには再起動が要ります。** 素通しを入れる前に済ませてください。4台構成へ戻す時は、4台とも64Kにそろえます。詳しくは [10. 欠点と制限](#10-欠点と制限) にあります。

## この手順書について

DGX Spark 4台を輪につないだまま、**3台で DeepSeek(spark-ds41f 1221)を動かし、残りの1台を別の用途に空ける**ための手順です。ケーブルの差し替えも本体の再起動も要りません。

- **必要な人:** 4台をスイッチなしで輪(1-2-3-4-1)につないでいて、3台だけで動かしたい人
- **不要な人:** 3台を三角形に直結できる人。公開レシピの `tp3-triangle` がそのまま使えます
- **先に読む所:** [10. 欠点と制限](#10-欠点と制限)。素通し機では RDMA が使えなくなります
- **元のレシピ:** [christopherowen/spark-ds41f](https://github.com/christopherowen/spark-ds41f) のタグ `spark-ds41f-1221`

## おすすめ: エージェントに設定させる

ポート名、IP アドレス、MAC アドレスは環境ごとに違います。手で入力するより、4台に SSH で入れるコーディングエージェント(Claude Code、Codex など)にこのリポジトリを読ませ、自分の環境に合わせて設定させるのがおすすめです。次の依頼文をそのまま貼れます。

```text
https://github.com/mxrwz/spark-ds41f-ring-passthrough の README.md と AGENTS.md を読み、
その手順に沿って、私の DGX Spark 4台に素通し(パススルー)を設定してください。

まずは読み取りだけで、次の4つを調べてください。
- 配線(どの台のどのポートがつながっているか)
- ポート名
- 各ポートの IP アドレスと MAC アドレス
- 現在の親機

調べ終わったら、pt.env とノード一覧の案を見せてください。
私が了承するまで、設定の変更や DeepSeek の停止はしないでください。
```

[AGENTS.md](AGENTS.md) は、エージェント向けのルールです(英語)。DeepSeek の停止と `sudo` の前に了承を取ること、再起動やファームウェアのツールに手を出さないこと、確認に通るまで起動しないことなどを書いています。エージェントに最初から最後まで任せる確認はまだなので、出してきた案は中身を見てから了承してください。

手作業で進める時は、2章から順に進めます。

## 安全について

動いている機械の通信設定を変える手順なので、何をするかを先に書いておきます。

- **変える物:** `sudo` を使うのは手順4と手順8だけです。変えるのは CX7 のポートの IP アドレス、宛先 MAC の固定、転送ルール、RDMA デバイスで、どれも一時設定です
- **同梱のプログラム:** 2つだけです。`make-config.py` は手元の設定の写しを作り、`longread-check.py` は親機自身の DeepSeek(`127.0.0.1:8000`)に試験の文章を送ります
- **しないこと:** 外部へのデータ送信、追加のソフトの導入、自動起動の登録はしません。パスワードや鍵を書く所もありません
- **公開しない物:** 記入した `pt.env` と `*.local.json` には、自分の MAC アドレスや IP アドレスが入ります。人に渡したり公開したりしないでください

図の2枚のほかは、どれも普通の文字のファイルです。実行する前に中を読むか、エージェントに「危ない所がないか、実行せずに調べて」と頼んで確かめてください。

## 同梱のファイル

本文のコードと同じ中身です。写す代わりに使えます。

| ファイル | 使う所 |
|---|---|
| `AGENTS.md` | エージェント向けのルール |
| `pt.env.example` | 手順3。`~/pt.env` として置き、自分の値に直す(`pt.env.en.example` は注釈が英語の同じ物) |
| `nodes-passthrough.example.json` | 手順6-1。`config/nodes-passthrough.local.json` として置き、自分の値に直す |
| `make-config.py` | 手順6-2 |
| `longread-check.py` | 手順7-2 |

## 1. 仕組み

`tp3-triangle` は3台が互いに直結している前提ですが、輪では子機1と子機2の間に線がありません。そこで素通し機の通信カード(CX7)に、片側から入った通信を反対側へそのまま出させます。

```text
          親機
        /      \
    子機2      子機1
        \      /
        素通し機
```

この手順書では、台を番号ではなく役割で呼びます。

| 役割 | 例での台 | すること | `rank` |
|---|---|---|---|
| 親機 | Spark1 | 起動コマンドを実行する台。DeepSeek の API もここで受け付ける | 0 |
| 子機1 | Spark2 | 親機の隣 | 1 |
| 素通し機 | Spark3 | 親機の**向かい**。DeepSeek から外れ、通信だけを通す | なし |
| 子機2 | Spark4 | 親機のもう一方の隣 | 2 |

**親機は設定で決まります。** ノード一覧で `"head": true` と `"rank": 0` が付いた台が親機です。今の4台構成の親機をそのまま使い、輪の向かいの台を素通し機にしてください。親機が Spark1 でない時は、番号を輪の順にずらして読み替えます。

```bash
# 今の親機を調べる(spark-ds41f のフォルダで、4台構成のノード一覧を指定する)
grep -B4 '"head": true' config/nodes-ring4.local.json
```

素通しの動き:

1. 子機1と子機2は、相手宛ての通信を「素通し機のポート」へ送る(宛先 MAC の固定)
2. 素通し機のカードが宛先 MAC を本当の相手に書き換え、反対のポートから出す(`tc` の転送ルール)
3. 素通し機自身が RDMA の通信を受け取らないよう、RDMA デバイスを外す

転送はカードの中で終わるので、素通し機の CPU と GPU はほとんど使いません。

> **どれも一時設定です。** 子機1・子機2・素通し機のどれかを再起動したり `netplan apply` を実行したりすると消えるので、手順4からやり直します。素通し機でコンテナや画像生成を起動・停止するだけなら消えません。

## 2. 始める前に

- [ ] 4台構成(`tp4-ring`)で 1221 が一度は動いている(モデルとイメージが親機と子機2台にある)
- [ ] 親機と子機2台のカーネルは `7.0.0-1019-nvidia-64k`。素通し機は64Kでも4Kでもよい
- [ ] 子機1・子機2・素通し機で `sudo` が使える
- [ ] ケーブル1本につきポートが2つ(系統Aと系統B)あり、どれも MTU 9000 で、IP アドレスが付いている
- [ ] 素通し機の CX7 の4つのポートで、カード内の転送が使える。次のコマンドで4行とも `on` ならよい

```bash
# 素通し機
for d in enp1s0f0np0 enp1s0f1np1 enP2p1s0f0np0 enP2p1s0f1np1; do
  echo "$d mtu=$(cat /sys/class/net/$d/mtu) $(ethtool -k $d | grep hw-tc-offload)"
done
```

**やってはいけないこと**

- `mstconfig` や `mstflint` を実行しない。読むだけでも避けてください。CX7 のポートが落ちて上がるとカーネルごと落ち、電源の長押しが必要になることがあります
- 家庭内 LAN のポート(`enP7s7` など)には、この手順のコマンドを実行しない

## 3. 自分の環境の値を書く

次の内容を `~/pt.env` として保存し、**子機1・子機2・素通し機に同じ物を置きます**。ポート名と IP は例です。自分の配線に合わせて直してください。

```bash
# --- ポート名 ---
W1_A_DEV=enp1s0f1np1      # 子機1の、素通し機につながるポート(系統A)
W1_B_DEV=enP2p1s0f1np1    # 同(系統B)
W2_A_DEV=enp1s0f0np0      # 子機2の、素通し機につながるポート(系統A)
W2_B_DEV=enP2p1s0f0np0    # 同(系統B)
P_A_TO1=enp1s0f1np1       # 素通し機の、子機1側のポート(系統A)
P_B_TO1=enP2p1s0f1np1     # 同(系統B)
P_A_TO2=enp1s0f0np0       # 素通し機の、子機2側のポート(系統A)
P_B_TO2=enP2p1s0f0np0     # 同(系統B)

# --- RDMA での名前 ---
W1_A_HCA=rocep1s0f1
W1_B_HCA=roceP2p1s0f1
W2_A_HCA=rocep1s0f0
W2_B_HCA=roceP2p1s0f0

# --- IP アドレス(すべて /24)---
W1_A_IP=10.40.1.1         # 子機1の今の IP アドレス。変えない
W1_B_IP=10.41.1.1
W2_A_OLD=10.40.2.1        # 子機2の今の IP アドレス
W2_B_OLD=10.41.2.1
W2_A_IP=10.40.1.3         # 子機2の新しい IP アドレス。子機1と同じサブネットの空き番号
W2_B_IP=10.41.1.3

# --- MAC(下のコマンドで調べて書く)---
W1_A_MAC=xx:xx:xx:xx:xx:xx
W1_B_MAC=xx:xx:xx:xx:xx:xx
W2_A_MAC=xx:xx:xx:xx:xx:xx
W2_B_MAC=xx:xx:xx:xx:xx:xx
P_A_TO1_MAC=xx:xx:xx:xx:xx:xx
P_B_TO1_MAC=xx:xx:xx:xx:xx:xx
P_A_TO2_MAC=xx:xx:xx:xx:xx:xx
P_B_TO2_MAC=xx:xx:xx:xx:xx:xx
```

MAC と今の IP アドレスは、子機1・子機2・素通し機でそれぞれ次のコマンドを実行すると表示されます。

```bash
for d in enp1s0f0np0 enp1s0f1np1 enP2p1s0f0np0 enP2p1s0f1np1; do
  echo "$d $(cat /sys/class/net/$d/address) $(ip -4 -o addr show dev $d | awk '{print $4}')"
done
```

`W2_A_IP` と `W2_B_IP` には、素通し機が使っている番号(例では `.2`)と重ならない物を選びます。子機2を子機1と同じサブネットへ移すのは、2台を直結に見せるためです。

## 4. 素通しを入れる

順番どおりに実行します。

### 4-1. DeepSeek を止める(親機)

```bash
cd ~/projects/spark-ds41f
bin/spark --cluster-config config/cluster.json --shape tp4-ring cluster stop --apply
```

4台とも `docker ps` に `spark-ds41f` が出ないことを確かめます。

### 4-2. 子機2の IP アドレスを替え、宛先を固定する(子機2)

```bash
. ~/pt.env
sudo ip -4 addr del $W2_A_OLD/24 dev $W2_A_DEV
sudo ip -4 addr add $W2_A_IP/24 dev $W2_A_DEV
sudo ip -4 addr del $W2_B_OLD/24 dev $W2_B_DEV
sudo ip -4 addr add $W2_B_IP/24 dev $W2_B_DEV
sudo ip neigh replace $W1_A_IP lladdr $P_A_TO2_MAC dev $W2_A_DEV nud permanent
sudo ip neigh replace $W1_B_IP lladdr $P_B_TO2_MAC dev $W2_B_DEV nud permanent
```

古い IP アドレスは必ず消します。1221 は、1つのポートに IPv4 アドレスが1つだけであることを起動前に調べます。

### 4-3. 宛先を固定する(子機1)

```bash
. ~/pt.env
sudo ip neigh replace $W2_A_IP lladdr $P_A_TO1_MAC dev $W1_A_DEV nud permanent
sudo ip neigh replace $W2_B_IP lladdr $P_B_TO1_MAC dev $W1_B_DEV nud permanent
```

固定する MAC は**相手の物ではなく、素通し機の手前側のポートの物**です。

### 4-4. 転送ルールを入れる(素通し機)

```bash
. ~/pt.env
for d in $P_A_TO2 $P_A_TO1 $P_B_TO2 $P_B_TO1; do
  sudo ip link set dev $d promisc off
  sudo tc qdisc add dev $d clsact
done

# relay 受信ポート 送信ポート 送り元MAC 受信ポートのMAC 相手のIP 相手のMAC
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

- `skip_sw` は「カードの中だけで処理する」という指定です。カードが受け付けない時は、遅い動きに切り替わらずエラーになります
- `clsact` の行で `File exists` と出たら、そのポートにはすでに別の `tc` の設定があります。`tc filter show dev <ポート名> ingress` で中身を確かめてください

### 4-5. RDMA デバイスを外す(素通し機)

```bash
for a in /sys/bus/auxiliary/devices/mlx5_core.rdma.*; do
  basename $a | sudo tee /sys/bus/auxiliary/drivers/mlx5_ib.rdma/unbind
done
ls /sys/class/infiniband
```

最後の `ls` に `roce…` が1つも出なければ成功です。**これを忘れると ping だけが通り、DeepSeek の通信は通りません。** RDMA の通信を素通し機自身が先に受け取ってしまうためです。

外している間、素通し機では RDMA を使えません。普通のネットワークには影響しません。

## 5. 素通しを確かめる

DeepSeek を起動する前に確かめます。

**① カードに載ったか(素通し機)** — 4つのポートすべてで `in_hw` と出ること。

```bash
. ~/pt.env
for d in $P_A_TO2 $P_A_TO1 $P_B_TO2 $P_B_TO1; do
  echo "$d $(tc filter show dev $d ingress pref 48100 | grep -ow in_hw)"
done
```

**② 大きい ping(子機2)** — どちらも3回とも返ること。

```bash
. ~/pt.env
ping -M do -s 8972 -c 3 -I $W2_A_IP $W1_A_IP
ping -M do -s 8972 -c 3 -I $W2_B_IP $W1_B_IP
```

**③ RDMA(子機1で待ち受け、子機2から送る)** — こちらの環境では毎秒 11,000 MB を超えました。

```bash
# 先に子機1
. ~/pt.env
G=$(show_gids | awk -v d=$W1_A_HCA -v ip=$W1_A_IP '$1==d && $5==ip && $6=="v2"{print $3}')
ib_write_bw -d $W1_A_HCA -x $G -s 2097152 -D 3 -F
```

```bash
# 続けて子機2
. ~/pt.env
G=$(show_gids | awk -v d=$W2_A_HCA -v ip=$W2_A_IP '$1==d && $5==ip && $6=="v2"{print $3}')
ib_write_bw -d $W2_A_HCA -x $G -s 2097152 -D 3 -F $W1_A_IP
```

系統Bも、`_A_` を `_B_` に替えて同じように確かめます。

## 6. 1221 の設定を作る(親機)

元の `config/cluster.json` は変えず、写しを作ります。`*.local.json` は git の管理から外れているので、レシピ本体は変更なしのままです。

### 6-1. ノード一覧

`config/nodes-passthrough.local.json` として保存します。`ssh_user`、`management_ip`、ポート名、サブネットを自分の値に直してください。`roce_peer_hcas` には、相手の `rank` ごとに、その相手へつながる自分のポートを書きます。`rank` は、親機が0、子機1が1、子機2が2です。`name` は自分の台の名前に合わせます。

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

子機1と子機2は「直結の相手」として書きます。素通し機はどこにも出てきません。

### 6-2. 1221 の設定の写し

次を `make-config.py` として保存し、`~/projects/spark-ds41f` で実行します。引数は親機の `management_ip` です。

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

1221 の `tp3-triangle` から変えるのは、次の4つです。

| 項目 | 値 | 変えないとどうなったか |
|---|---|---|
| `NCCL_IB_ECE_ENABLE` | `0` | 素通しの区間だけ極端に遅くなり、生成が毎秒0.5トークン以下になった(1214で確認) |
| `SPARKNET_ROCE_HOST_WAKE` | `0` | 2台間の通信の検査が時間切れで落ちた(1214で確認) |
| `max_num_batched_tokens` | `4192` | 起動も短い会話も正常に見えるのに、約4,000トークンを超える入力の**中身が壊れた** |
| `kv_cache_memory_bytes` | `4194304000` | 起動の途中で親機の空きメモリが足りなくなり、安全装置が止めた |

`max_num_batched_tokens` で中身が壊れる原因は分かっていません。4192 より上げる時は、必ず手順7-2の試験をやり直してください。

### 6-3. 子機1と子機2に配る

作った2つを、子機1と子機2の同じ場所にも置きます。

```bash
for h in spark2 spark4; do      # 子機1と子機2
  scp config/cluster-passthrough.local.json config/nodes-passthrough.local.json \
    $h:projects/spark-ds41f/config/
done
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle doctor
```

`doctor` は、上で変えた項目について `WARN: qualified config drift` を出します。これは想定どおりです。`ERROR` が出たら先に直します。

## 7. 起動して確かめる

### 7-1. 起動(親機)

```bash
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle \
  cluster start --replace --change-shape           # 計画を見るだけ
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle \
  cluster start --replace --change-shape --apply   # 起動
```

`cluster ready` が出れば起動完了です。こちらの環境では初回が約25分、2回目からは約100秒でした。

> **`rolling back` と出たら起動は失敗しています。** 起動ツールが直前の4台構成を自動で起動し直そうとしますが、素通し中は成り立たず、待ち続けます。Ctrl+C で止め、`bin/spark --cluster-config config/cluster.json --shape tp4-ring cluster stop --apply` で片付けてから原因を調べます。

### 7-2. 長い入力の試験(親機)

**必ず通してください。** 短い会話と速さが正常でも、長い入力だけ壊れていることがあります。長さの違う文章に合言葉を3つずつ埋め、書き写させる試験です。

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

`longread-check.py` として保存し、`python3 longread-check.py` で実行します。最後に `合格 PASS` と出れば完了です。

### 7-3. 速さの目安

こちらの環境での値です(DeepSeek 単独、素通し機は4Kカーネル)。起動直後は半分ほどの速さになるので、3分ほど置いてから測ってください。

| | トークン/秒 |
|---|---|
| 文章を作る速さ(Decode) | 79.0 |
| 入力を読む速さ(Prefill) | 6,932 |

## 8. 4台構成へ戻す

入れた時と逆に外します。素通し機で動かしている物は先に止めます。

**① 3台を止める(親機)**

```bash
cd ~/projects/spark-ds41f
bin/spark --cluster-config config/cluster-passthrough.local.json --shape tp3-triangle cluster stop --apply
```

**② 転送ルールを消し、RDMA デバイスを戻す(素通し機)**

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

手順4-4で `File exists` が出たポートでは、`tc qdisc del` を実行しないでください。元からあった設定まで消えます。

**③ 固定を外す(子機1)**

```bash
. ~/pt.env
sudo ip neigh del $W2_A_IP dev $W1_A_DEV
sudo ip neigh del $W2_B_IP dev $W1_B_DEV
```

**④ 固定を外し、IP アドレスを戻す(子機2)**

```bash
. ~/pt.env
sudo ip neigh del $W1_A_IP dev $W2_A_DEV
sudo ip neigh del $W1_B_IP dev $W2_B_DEV
sudo ip -4 addr del $W2_A_IP/24 dev $W2_A_DEV
sudo ip -4 addr add $W2_A_OLD/24 dev $W2_A_DEV
sudo ip -4 addr del $W2_B_IP/24 dev $W2_B_DEV
sudo ip -4 addr add $W2_B_OLD/24 dev $W2_B_DEV
```

**⑤ 4台で起動する(親機)** — 4台とも64Kカーネルであることを確かめてから実行します。

```bash
bin/spark --cluster-config config/cluster.json --shape tp4-ring cluster start --replace --change-shape --apply
```

## 9. うまくいかない時

| 症状 | 見る所 |
|---|---|
| `tc filter add` がエラーになる | `hw-tc-offload` が `on` か(手順2) |
| ping も通らない | `pt.env` の MAC。手順4-2と4-3は素通し機のポート、4-4の書き換え先は本当の相手 |
| 転送ルールは `in_hw` なのに通らない | 素通し機のポートが promisc になっていないか。`ip -d link show dev <ポート名>` で `promiscuity 0` ならよい |
| ping は通るが RDMA が通らない | 素通し機の RDMA デバイスが残っている(手順4-5) |
| `ib_write_bw` は速いのに生成が極端に遅い | `NCCL_IB_ECE_ENABLE=0` が入っているか |
| 起動途中に終了コード137で止まる | `kv_cache_memory_bytes` の値と、親機の空きメモリ |
| 短い会話は正常なのに長文の答えがおかしい | `max_num_batched_tokens` が 4192 か。手順7-2をやり直す |
| 昨日まで動いていたのに通らない | 子機1・子機2・素通し機のどれかが再起動していないか。手順4からやり直す |

## 10. 欠点と制限

**RDMA が使えなくなるのは素通し機だけです。** DeepSeek を動かす3台は、これまでどおり RDMA で通信します。

| 欠点 | 内容 |
|---|---|
| 素通し機で RDMA を使えない | CX7 の4つのポートすべてで RDMA デバイスを外すため。素通し機を別の台と組ませて RDMA で動かすことはできない。1台で完結する推論や画像生成、普通のネットワークは使える |
| 再起動で消える | 子機1・子機2・素通し機のどれかが再起動したら、手順4からやり直す。自動で入れ直す仕組みは付けていない |
| 素通し機が止まると DeepSeek も止まる | 子機1と子機2の通信が素通し機を通るため。空けた台でも、自由に再起動はできない |
| 4台構成より遅い | 元のレシピの公表値では、1会話の生成が毎秒 90.0(4台、1221)と 71.5(3台、1209)トークン。131Kの入力を読む速さは 15,230 と 7,720 |
| 元のレシピの検証済み設定から外れる | 一度に処理する量を 15,456 から 4,192 に、会話を覚えておく領域を1台あたり約4.9GiB から約3.9GiB に減らしている。`doctor` も警告を出す |
| 切り替えに停止が要る | 4台構成と3台構成の切り替えでは、DeepSeek を止めて IP アドレスと転送ルールを入れ替える |
| 混雑に弱い可能性がある | カード内の転送は、詰まった時に送り手を待たせられない。1214 での測定では、受け側の取りこぼしが全体の約0.0007%あった。生成は正常だったが、長期間の連続運転は試していない |

RDMA を残したまま素通しする方式もあります。通信に目印を付けて区別する方式で、元のレシピの作者が実験で使ったことがあります。こちらの環境でも一度試しましたが、`NCCL_IB_ECE_ENABLE=0` を見つける前だったため速さが出ず、その後は試し直していません。

## 11. この手順書の確かめ具合

- **実機で動いた物:** この素通しの設定と、手順6と同じ 1221 の設定。2026年12月23日に3台構成で動かし、速さを測りました。その時の台は、親機が Spark2、子機1が Spark3、素通し機が Spark4、子機2が Spark1 です。この手順書の例とは番号だけが違い、つなぎ方の形は同じです
- **まだ試していない物:** この文書のコマンドを最初から順に実行する通し確認、エージェントに最初から最後まで任せる設定、例のとおり Spark1 を親機にした起動、親機の隣の台を素通し機にする形、別の環境での導入
- **確認した環境:** DGX Spark 4台、Ubuntu 24.04、CX7 ファームウェア 28.45.4028、NVIDIA ドライバ 580.178.04。ほかの版での動作は未確認です

## 12. ライセンス

この手順書と同梱のファイルは Apache License 2.0 です。無保証なので、自分の責任で使ってください。

[spark-ds41f](https://github.com/christopherowen/spark-ds41f)(Apache License 2.0)の本体とモデルは入れていません。それぞれの公開元から取得し、そちらの条件に従ってください。この手順書は個人が作ったもので、spark-ds41f の作者や NVIDIA の公式の文書ではありません。
