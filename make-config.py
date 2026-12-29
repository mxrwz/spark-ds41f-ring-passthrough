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
