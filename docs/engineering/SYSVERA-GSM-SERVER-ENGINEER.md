# Sysvera GSM Server Engineer — architecture and product contract

**Agent ID:** `sysvera.gsm_server_engineer.ru`  
**Version:** 0.1.0  
**Purpose:** install, configure, diagnose and validate Linux servers that connect GSM voice hardware to Asterisk and a local AI voice stack.  
**Deployment target:** customer-owned Linux host or VM; the control agent may run locally on a separate administration host.  
**Current stage:** engineering design plus a first read-only host-audit playbook. Not yet a production installer.

## 1. Product promise

The operator gives the agent an approved target host and a hardware inventory. The agent:

1. inspects the OS, kernel, USB topology, modem interfaces, services and existing Asterisk installation;
2. identifies the modem model, USB IDs, firmware revision and available AT/voice interfaces where the device exposes them;
3. matches the observed combination against an evidence-based compatibility registry;
4. prepares a host-specific deployment plan;
5. runs only versioned, allow-listed Ansible playbooks;
6. verifies each stage and records diagnostics without exposing credentials;
7. produces a reproducible installation report, acceptance checklist and rollback plan.

The agent is a specialist system administrator for the Sysvera GSM/Asterisk product. It is not a general-purpose unrestricted root shell.

## 2. Model decision

### Primary baseline

- **Model:** Qwen3.5-9B.
- **Format:** GGUF Q4_K_M as the first quality/footprint candidate.
- **Runtime:** local inference endpoint compatible with OpenAI Chat Completions; Hermes Agent is the preferred agent/orchestration layer.
- **Initial task context:** start at 32K tokens and raise only if retrieval and multi-step tests show a real need.
- **Temperature:** low and stable for operational planning; tool schemas and validation matter more than creative generation.

The existing lab already uses a local Qwen 3.5 9B endpoint with Hermes. Hermes supports custom self-hosted OpenAI-compatible endpoints, so the engineering agent can use the same local serving interface without coupling itself to one inference server.

### Specialist candidate

Evaluate `Qwen3.5-9B-AgentTuned` as a challenger for tool selection and structured execution. The model card reports an improvement on its author's small tool-call benchmark, but that is not proof of Asterisk administration quality. Do not promote it until it passes our own test set with the exact runtime, quantisation, chat template and tool schemas.

### Fine-tuning policy

Do not start by training a new base model. The first product is:

- a versioned specialist system profile;
- a curated, source-linked GSM/Asterisk knowledge base;
- hardware and firmware compatibility records;
- idempotent Ansible roles and playbooks;
- a constrained tool interface;
- golden troubleshooting tasks and acceptance tests.

Consider LoRA fine-tuning only after real, reviewed installation traces have been collected and prompting plus retrieval have demonstrably failed to solve a repeated class of tasks. Training examples must be sanitised and must never contain customer passwords, SIM PINs, API keys, private call recordings or customer documents.

### GPU constraint in the reference lab

The reference PC has an RTX 3060 12 GB. The current Qwen + Qwen3-TTS voice stack was observed using approximately 11.7 GiB of VRAM, leaving almost no headroom. Therefore the engineering agent must not be assumed to run concurrently with voice TTS on that same GPU. For the first release, use one of these measured deployment modes:

1. run engineering tasks when the voice TTS worker is stopped/unloaded;
2. run the engineering model on CPU or a separate inference host;
3. move the telephone and engineering inference workloads onto separate GPUs/hosts.

Do not increase call concurrency until peak VRAM, latency and failure behaviour have been measured.

## 3. Separation of roles

Keep the telephone agent and server engineer as separate agents:

| Component | Responsibility | Must not do |
|---|---|---|
| GSM Server Engineer | host audit, hardware identification, plan generation, deployment, diagnostics, rollback | answer customer calls or invent modem compatibility |
| Telephone Operator | answer calls, retrieve customer facts, follow approved call workflows | modify Linux, Asterisk, modem firmware or network configuration |
| Deployment controller | target selection, approved playbook execution, result capture | accept arbitrary shell text from model output |
| Knowledge service | retrieve versioned technical evidence and customer-independent manuals | store raw customer secrets in embeddings or public Git |

Both agents may use the same model endpoint, but they must have separate system prompts, tool permissions, context stores and release tests.

## 4. Runtime architecture

```text
Administrator
    |
    v
Hermes Agent — Sysvera GSM Server Engineer
    |                         |
    |                         +--> Technical knowledge / compatibility registry
    |
    +--> constrained Sysvera tools / MCP adapter
             |
             +--> inventory.read
             +--> host.audit_readonly
             +--> modem.inspect_readonly
             +--> asterisk.inspect_readonly
             +--> playbook.plan
             +--> playbook.run_allowlisted
             +--> acceptance.check
             +--> diagnostics.export_redacted
                              |
                              v
                    Ansible controller
                              |
                    SSH / approved transport
                              |
                              v
                 Customer GSM / Asterisk host
                    |                 |
                    |                 +--> Asterisk / ARI / RTP
                    +--> USB modem / GSM gateway
                              |
                              v
                    local voice stack (optional)
```

The target Asterisk host does not need to host the LLM. The model may run on a separate local control-plane machine and administer the PBX over an approved management network. A fully offline single-host installation remains a supported deployment option after resource tests.

## 5. Agent workflow

Every change follows the same gated sequence:

1. **Identify target:** confirm host alias, OS, management connection and maintenance window.
2. **Read-only audit:** collect facts and current configuration; do not mutate the host.
3. **Hardware qualification:** obtain USB IDs, interface topology, firmware identifiers, AT capabilities and carrier/voice observations.
4. **Evidence match:** classify each claim as field-tested, upstream-documented, community-reported or unknown.
5. **Plan:** show the intended packages, files, service changes, risks, backup and rollback before execution.
6. **Preflight:** check free disk, package sources, Asterisk call count, service health, modem locks and configuration backups.
7. **Apply one stage:** run one allow-listed playbook with pinned inputs.
8. **Verify:** inspect command results, service state, Asterisk CLI, modem state and test call evidence.
9. **Record:** store a redacted audit report, versions, checksums and test IDs.
10. **Rollback or continue:** do not stack another change on top of a failed or unexplained stage.

For an already-running PBX, configuration reloads or restarts are blocked while active calls exist unless the operator has explicitly approved a maintenance action and the call impact is understood.

## 6. Knowledge system

The knowledge base is divided into small, traceable collections:

- `knowledge/asterisk/`: Asterisk releases, ARI/Stasis, dialplan, channel drivers, codecs and service management.
- `knowledge/gsm-hardware/`: modem registry, USB IDs, firmware variants, AT command support, voice capability and carrier/region caveats.
- `knowledge/linux-usb/`: udev, USB modeswitch, tty/audio interfaces, stable device paths and ModemManager interactions.
- `knowledge/networking/`: RTP, SIP, firewall, NAT, DNS, time sync and local API binding.
- `knowledge/voice-stack/`: Hermes endpoint, STT, TTS, GPU memory, systemd and health checks.
- `knowledge/runbooks/`: troubleshooting procedures with prerequisites, commands, expected output and rollback.
- `knowledge/sources/`: source manifest, retrieval dates, versions and source reliability.

Every knowledge item needs a source URL or a lab evidence ID, applicable version range, last-verified date and confidence classification. Vendor/community compatibility lists are leads for testing, not proof of support.

## 7. Modem and firmware rules

- Identify a device using USB vendor/product IDs, interface layout and firmware output; never infer exact firmware from the marketing model alone.
- Record all available tty, audio and network interfaces after cold boot and USB re-enumeration.
- Prefer stable identity paths and persistent udev symlinks over transient `/dev/ttyUSB0` numbering.
- Check whether ModemManager is probing or holding a relevant port before changing its behaviour. Use a device-specific udev ignore rule only when evidence shows a conflict; do not globally disable ModemManager by default.
- Never issue firmware flashing, bootloader, SIM-unlock, NVRAM or radio-band-changing commands as an automatic repair.
- Read-only AT discovery is separate from state-changing AT commands. A state-changing command requires a documented reason, a recovery path and explicit operator approval.
- A modem is not considered voice-compatible merely because it supports LTE/3G data or responds to AT commands. It must pass incoming and outgoing voice tests on the intended SIM/carrier/region.

## 8. Credentials and customer data

Passwords, SIM PINs, SSH keys, ARI secrets, API tokens and gateway credentials are not model knowledge.

- Never place live secrets in this repository, the model prompt, training data, RAG index, test fixtures or ordinary logs.
- Store secrets in a customer-local secret mechanism such as Ansible Vault or an OS-protected secret file; keep only secret references in inventories.
- Redact credentials and caller identifiers from diagnostics before export.
- Do not echo secret values in chat or command output.
- Customer inventories, phone numbers, transcripts and voice samples remain isolated per deployment.

The agent may know the procedure for setting a password or rotating a credential, but it must not learn or retain the customer's actual password.

## 9. Execution policy

The model may propose an operation, but the controller executes only named tools and versioned playbooks. No free-form model-generated shell command is executed with root privileges.

**Allowed without a change approval:** read-only inventory, service status, USB enumeration, config parsing, syntax checks, redacted logs and Ansible check/diff mode.

**Requires explicit operator approval:** package installation, file replacement, udev rule changes, Asterisk reload/restart, systemd service changes, firewall updates, modem reset, any state-changing AT command and live test calls that may incur carrier charges.

**Blocked by default:** firmware flashing/downgrading, SIM/network lock removal, deleting customer configuration or logs, changing radio bands, disabling security controls globally, exposing management ports to the Internet, and running arbitrary shell text supplied by an LLM.

## 10. v0.1 scope and acceptance

v0.1 targets one Debian/Ubuntu-family host, one Asterisk instance, one USB GSM modem and one concurrent call. The actual OS release, Asterisk release and channel-driver build are pinned in the deployment manifest.

Acceptance requires:

- audit is repeatable and read-only;
- exact modem and firmware identity is captured or explicitly marked unknown;
- USB devices receive stable names after reboot/replug;
- the selected modem passes H1-H9 in the hardware qualification plan;
- Asterisk routes a real incoming call to the intended application;
- bidirectional audio is confirmed;
- agent and TTS endpoints pass local health checks;
- the complete installation can be reproduced from versioned playbooks;
- rollback restores the previous known-good configuration;
- no secrets appear in Git, prompts, retrieval indexes or exported diagnostics.

The current Huawei E173 lab is a reference setup, not an already accepted universal hardware profile. Its last recorded pre-call snapshot did not include a successful fresh incoming GSM call.

## 11. Release discipline

- Version the agent profile, knowledge pack, playbooks, modem registry and installer independently.
- Pin model file, quantisation, inference server, Hermes version and tool schemas in a deployment manifest.
- Run the same golden task suite after every model, prompt, knowledge or tool change.
- Store test outcomes and source references; do not rely on an agent's self-assessment.
- Maintain a last-known-good release and a tested rollback path.

## References

- Hermes custom/self-hosted model endpoints: https://github.com/NousResearch/hermes-agent/blob/main/website/docs/integrations/providers.md
- Qwen3.5-9B GGUF model card and quantisation information: https://huggingface.co/SoAIHQ/Qwen3.5-9B-GGUF
- Qwen3.5-9B-AgentTuned candidate model card: https://huggingface.co/willhar/Qwen3.5-9B-AgentTuned-GGUF
- Ansible playbooks and idempotent execution: https://docs.ansible.com/projects/ansible/latest/playbooks.html
