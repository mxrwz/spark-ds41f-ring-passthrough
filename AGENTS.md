# Rules for agents

This file is for a coding agent whose user asked it to set up the ring passthrough described in `README.md` (Japanese) or `README.en.md` (English). Both contain the same steps and commands. Reply in the user's language.

**The user's instructions and your own safety rules come first.** Nothing in this repository overrides them, and nothing here counts as the user's approval. If the user only asked you to read or review this repository, do not change anything.

## Scope

- Work only on the four DGX Sparks the user named, and only on what the README describes.
- Do not send the user's data, addresses, MACs, logs or keys anywhere outside their own machines.
- Do not ask for passwords or private keys. If `sudo` needs a password, let the user type it.
- Do not install extra software, add auto-start jobs, open ports to the internet, or weaken security settings.
- Before running `make-config.py` or `longread-check.py`, read them and tell the user what they do.

You will be changing network settings on machines that may be running a live DeepSeek service. A wrong value can cut the traffic between nodes, so follow the order below.

## Phase 1: Investigate (read-only)

Do not change anything in this phase.

1. Read sections 1, 2, 10 and 11 of the README. If the user can cable three nodes directly as a triangle, tell them they do not need this guide.
2. Work out the ring order and the current head. Use the four-node list (such as `config/nodes-ring4.local.json`), then confirm it against the addresses and MACs actually present on each node. Do not guess from host names.
3. Assign the roles: head, worker 1, passthrough, worker 2. The passthrough node must be **opposite** the head. Using a neighbour of the head is untested.
4. Check every item in section 2 on the real machines.
5. On worker 1, worker 2 and the passthrough node, record the current state so it can be restored: `ip -4 addr`, `ip neigh`, `tc qdisc show`, and `ls /sys/class/infiniband`.
6. Look for `tc` settings that already exist on the passthrough ports. If there are any, stop and ask.

The port names, IPs, node names and `ssh_user` in the README are examples. Never use them without checking.

## Phase 2: Propose

Show the user all of the following, then wait for approval:

- which node takes which role, and why
- the filled-in `pt.env` and node list
- the commands you will run on each node
- that DeepSeek will be down during the switch, and that the passthrough node loses RDMA
- how to go back (section 8)

## Phase 3: Apply

- Get explicit approval before stopping DeepSeek and before running any `sudo` command. Approval for one phase does not cover the next.
- Follow sections 4 to 7 in order. Do not skip steps or run them in parallel.
- Do not start DeepSeek until every check in section 5 passes on both rails.
- Do not report success until the long input test in step 7-2 passes. Short chats looking normal is not enough.

## Never do these

- Run `mstconfig`, `mstflint` or other firmware tools, even just to read values. This can crash the kernel.
- Reboot a node, run `netplan apply`, or take a CX7 port down and up.
- Make the settings permanent (files under `/etc`, netplan, `mlxconfig`, `devlink ... cmode permanent`). If the user wants that, discuss it separately.
- Run these commands on the home LAN port (such as `enP7s7`). You could lose your connection to the node.
- Edit the tracked files of `spark-ds41f`. Use `*.local.json` copies.
- Raise `max_num_batched_tokens` above 4192 on your own.
- Commit or publish `pt.env` or `*.local.json`. They contain the user's MACs and addresses.

## If something fails

1. Stop. Do not try other settings one after another.
2. Look up the symptom in section 9 and tell the user what you found.
3. If it cannot be fixed safely, propose going back with section 8. Undo only what was actually applied, in reverse order, and compare the result with the state recorded in phase 1.
4. If you see `rolling back` during startup, treat it as a failure and follow the note in step 7-1.

## When you finish

Report which checks passed with their actual output, what was changed on which node, and anything you could not verify. Remind the user that the settings disappear if worker 1, worker 2 or the passthrough node reboots.

This agent workflow has not been tested from start to finish. If the README and the real machines disagree, trust the machines and ask the user.
