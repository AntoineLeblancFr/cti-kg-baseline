"""The two target vocabularies, as interchangeable parts of the same pipeline.

A task gives the prompt skeleton (prompts.py) its schema block, guidelines and worked example, and
turns the per-chunk outputs into one document graph. Chunking, prompting strategy, parsing and the
LLM are shared, so a difference between the benchmarks comes from the vocabulary only.

- ChronoCTITask: nodes are the 120 ATT&CK techniques of ChronoCTI; relations NEXT (directed),
  OVERLAP and CONCURRENT (symmetric). Cross-chunk reconciliation is the identity on technique IDs.
- CTINexusTask: the entity classes of the CTINexus gold annotation, open-vocabulary relations.
  Cross-chunk reconciliation and sanitisation are those of the paper (type partition, regex
  guardrails, ATT&CK-BERT threshold, degree pruning).
"""
import json
import re

from . import config as C
from . import data_chronocti, data_ctinexus

TECH_RE = re.compile(r"\bT(\d{4})(?:\.\d{3})?\b", re.IGNORECASE)


def _ids(text, prefix):
    return text.replace("{P}", prefix)


# =====================================================================================
# ChronoCTI vocabulary
# =====================================================================================
CHRONO_EXAMPLE = {
    "source": "ChronoCTI training report r-dfir-40 (train split; gold relations of the dataset)",
    "text": None,  # filled from report_sentences.json at load time
    "output": {
        "entities": [
            {"id": "{P}A1", "type": "T1190", "mention": "exploited CVE-2020-14882"},
            {"id": "{P}A2", "type": "T1203", "mention": "allowed them to execute code on the server"},
            {"id": "{P}A3", "type": "T1105", "mention": "downloaded and executed an xml file"},
            {"id": "{P}A4", "type": "T1059", "mention": "a PowerShell command to download and execute a script"},
            {"id": "{P}A5", "type": "T1105", "mention": "download XMRig and its config"},
            {"id": "{P}A6", "type": "T1053", "mention": "schedule a task for it’s update process"},
            {"id": "{P}A7", "type": "T1059", "mention": "runs update.ps1"},
            {"id": "{P}A8", "type": "T1496", "mention": "The server’s CPU was maxed out at 100%"},
        ],
        "relations": [
            {"source": "{P}A1", "target": "{P}A3", "relation_type": "NEXT"},
            {"source": "{P}A2", "target": "{P}A3", "relation_type": "NEXT"},
            {"source": "{P}A3", "target": "{P}A4", "relation_type": "NEXT"},
            {"source": "{P}A5", "target": "{P}A6", "relation_type": "NEXT"},
            {"source": "{P}A5", "target": "{P}A8", "relation_type": "NEXT"},
            {"source": "{P}A6", "target": "{P}A7", "relation_type": "OVERLAP"},
        ],
    },
    "thinking": """1. Actions and their techniques:
   - "exploited CVE-2020-14882": exploitation of a public web server -> T1190.
   - "allowed them to execute code on the server": code execution through the exploit -> T1203.
   - "downloaded and executed an xml file": transfer of a file to the victim -> T1105.
   - "a PowerShell command to download and execute a script": PowerShell -> T1059.
   - "download XMRig and its config": a second transfer -> T1105 (one action per occurrence).
   - "schedule a task for it’s update process" -> T1053.
   - "runs update.ps1": the task runs a PowerShell script -> T1059.
   - "The server’s CPU was maxed out at 100%": the miner uses the victim's resources -> T1496.
2. Temporal relations:
   - "Using this exploit, they downloaded ...": both exploitation actions come before the download: {P}A1 NEXT {P}A3, {P}A2 NEXT {P}A3.
   - The xml file "included a PowerShell command": the file is downloaded before the command runs: {P}A3 NEXT {P}A4.
   - "The script then downloads and executes XMRig ... and then sets a schedule task": {P}A5 NEXT {P}A6.
   - The miner exhausts the CPU after it is downloaded: {P}A5 NEXT {P}A8.
   - The scheduled task "runs update.ps1": the two actions run together and one requires the other: {P}A6 OVERLAP {P}A7.
3. Check: every technique is in the list, NEXT goes from the earlier to the later action, actions that
   are only listed together are not chained.""",
}


class ChronoCTITask:
    name = "chronocti"
    vocabulary = "ChronoCTI (120 ATT&CK techniques; NEXT / OVERLAP / CONCURRENT)"

    def __init__(self, oracle_techniques=False, prompt_version=1):
        self.techniques = data_chronocti.load_techniques()
        self.ids = {t["id"] for t in self.techniques}
        self.oracle = oracle_techniques
        self.prompt_version = prompt_version
        self.descriptions = data_chronocti.load_descriptions() if prompt_version >= 2 else {}
        self.example = dict(CHRONO_EXAMPLE, text=data_chronocti.load_report_text("r-dfir-40"))

    # ------------------------------------------------------------ prompt parts
    def schema_block(self):
        if self.prompt_version >= 2:
            return self._schema_block_v2()
        techs = "\n".join(f"- {t['id']}: {t['name']}" for t in sorted(self.techniques, key=lambda t: t["id"]))
        return f"""Node = an attack action, typed by ONE of these ATT&CK techniques (parent technique IDs only):
{techs}

Relations between two actions:
- NEXT (SOURCE -> TARGET): the target action is performed after the source action, one after the other.
- OVERLAP (symmetric): the two actions happen at the same time and their execution overlaps; one is
  used to carry out, or requires, the other (e.g. a script interpreter that writes a registry key).
- CONCURRENT (symmetric): the two actions happen in the same phase of the attack, at the same time
  but independently (e.g. several discovery commands launched in one batch)."""

    def _schema_block_v2(self):
        """v2 = v1 + a one-line ATT&CK description per technique (MITRE) + ChronoCTI's own relation definitions
        and temporal cue words (ChronoCTI paper; heuristics_* lists of construct_time_signal_heuristics.py).
        No sentence of the ChronoCTI reports is used."""
        techs = "\n".join(f"- {t['id']}: {t['name']} ({self.descriptions.get(t['id'], '')})"
                          for t in sorted(self.techniques, key=lambda t: t["id"]))
        return f"""Node = an attack action, typed by ONE of these ATT&CK techniques (parent technique IDs only;
in brackets, what the adversary does with it, from MITRE ATT&CK):
{techs}

Relations between two actions (definitions of the ChronoCTI annotation):
- NEXT (SOURCE -> TARGET): the two actions happen one after the other as time progresses; the source
  action comes first.
- OVERLAP (symmetric): the two actions happen at the same time and one requires the other to be carried
  out, i.e. one action is performed through or by means of the other.
- CONCURRENT (symmetric): the two actions happen at the same time, independently of each other, in the
  same phase of the attack.
Temporal cue words used by ChronoCTI (indicative only: the meaning of the sentence decides):
- NEXT: after, afterwards, following, immediately, instantly, later, next, then, succeeding, subsequent,
  subsequently; the reverse order: before, previous, previously, prior, preceding.
- OVERLAP: during, while, within, through, throughout.
- CONCURRENT: concurrent, concurrently, contemporary, simultaneous, simultaneously."""

    def guidelines(self, prefix, doc=None):
        if self.prompt_version >= 2:
            return self._guidelines_v2(prefix, doc)
        lines = [
            "An action is a concrete step performed by the adversary or by its tools in the text. Give it the ONE "
            "listed technique it instantiates, as its \"type\" (e.g. \"T1059\", never a sub-technique such as "
            "T1059.001). Skip actions that match no listed technique.",
            "Create one action per occurrence: the same technique can appear in several actions.",
            "\"mention\" is the shortest exact substring of the text that describes the action.",
            "Add a relation only when the text states or clearly implies it (\"after\", \"then\", \"once\", "
            "\"before\", \"while\", \"using\", \"which then\"...). Do not chain actions that are merely listed.",
            "NEXT goes from the earlier action to the later one. Give OVERLAP and CONCURRENT once per pair.",
            f"All entity IDs MUST start with \"{prefix}\" (e.g. {prefix}A1).",
        ]
        if self.oracle and doc is not None:
            allowed = ", ".join(sorted(doc["gold"]["nodes"]))
            lines.append(f"The full report contains only these techniques (not all of them occur in this excerpt): "
                         f"{allowed}. Do not use any other technique.")
        return lines

    def _guidelines_v2(self, prefix, doc=None):
        lines = [
            "An action is a concrete step performed by the adversary or by its tools in the text. Give it the ONE "
            "listed technique whose description matches what the action does (e.g. \"T1059\", never a sub-technique "
            "such as T1059.001). Skip actions that match no listed technique.",
            "Create one action per occurrence: the same technique can appear in several actions.",
            "\"mention\" is the shortest exact substring of the text that describes the action.",
            "Add a relation only when the text states or clearly implies it, following the definitions above. "
            "Do not chain actions that are merely listed.",
            "NEXT goes from the earlier action to the later one. Give OVERLAP and CONCURRENT once per pair.",
            f"All entity IDs MUST start with \"{prefix}\" (e.g. {prefix}A1).",
        ]
        if self.oracle and doc is not None:
            allowed = ", ".join(sorted(doc["gold"]["nodes"]))
            lines.append(f"The full report contains only these techniques (not all of them occur in this excerpt): "
                         f"{allowed}. Do not use any other technique.")
        return lines

    output_format = ('one JSON object {"entities": [...], "relations": [...]}. Each entity has "id", "type" '
                     '(technique ID) and "mention". Each relation has "source", "target" and "relation_type" '
                     '(NEXT, OVERLAP or CONCURRENT).')
    cot_steps = "actions and their techniques, temporal cues and relations, then a check of every relation"

    # ------------------------------------------------------------ chunk -> document graph
    def normalise_technique(self, value):
        m = TECH_RE.search(str(value or ""))
        if not m:
            return None
        tid = f"T{m.group(1)}"
        return tid if tid in self.ids else None

    def merge(self, chunk_outputs):
        """Union of the technique-level relations of all chunks (as in the gold, a pair can carry
        several labels when its actions occur several times). Votes = number of chunks."""
        nodes, edges, stats = {}, {}, {"invalid_technique": 0, "invalid_relation": 0, "self_pair": 0,
                                         "dangling": 0}
        for ci, parsed in enumerate(chunk_outputs):
            if not isinstance(parsed, dict):
                continue
            local = {}
            for e in parsed.get("entities", []) or []:
                tid = self.normalise_technique(e.get("type") or e.get("technique"))
                if not tid:
                    stats["invalid_technique"] += 1
                    continue
                local[e.get("id")] = tid
                nodes.setdefault(tid, {"id": tid, "mentions": []})
                if e.get("mention") and e["mention"] not in nodes[tid]["mentions"]:
                    nodes[tid]["mentions"].append(e["mention"])
            seen = set()
            for r in parsed.get("relations", []) or []:
                lab = str(r.get("relation_type", "")).upper().strip()
                a, b = local.get(r.get("source")), local.get(r.get("target"))
                if lab not in ("NEXT", "OVERLAP", "CONCURRENT"):
                    stats["invalid_relation"] += 1
                    continue
                if not a or not b:
                    stats["dangling"] += 1
                    continue
                if a == b:
                    stats["self_pair"] += 1
                    continue
                key = (a, b, lab) if lab == "NEXT" else (*sorted((a, b)), lab)
                if key in seen:
                    continue
                seen.add(key)
                edges.setdefault(key, {"source": key[0], "target": key[1], "label": lab, "votes": 0, "chunks": []})
                edges[key]["votes"] += 1
                edges[key]["chunks"].append(ci)
        return {"nodes": list(nodes.values()), "edges": list(edges.values()), "merge_stats": stats}


# =====================================================================================
# CTINexus vocabulary
# =====================================================================================
NEXUS_TYPES = [
    ("Attacker", "threat actor, group or unnamed adversary"),
    ("Malware", "malicious software, ransomware, backdoor, wiper, payload"),
    ("Tool", "legitimate or dual-use software used in the attack (PsExec, Cobalt Strike, PowerShell)"),
    ("Vulnerability", "a vulnerability, CVE or flaw"),
    ("Exploit Target", "what an exploit or a vulnerability targets"),
    ("Infrastructure", "systems, servers, networks, devices, platforms, services"),
    ("Organization", "companies, sectors, government bodies, security vendors, victims"),
    ("Account", "user or service accounts"),
    ("Credential", "passwords, keys, tokens"),
    ("Event", "an attack, campaign, incident or other occurrence"),
    ("Information", "data, documents or knowledge that is stolen, leaked or reported"),
    ("Location", "countries, regions, places"),
    ("Time", "dates, periods, durations"),
    ("Indicator:<kind>", "an observable; <kind> is one of File, IP, URL, Domain, Registry Key, Hash, Mutex, "
                         "User Agent, Email, Yara Rule, SSL Certificate"),
    ("Malware Characteristic:<kind>", "a property of malware; <kind> is one of Behavior, Capability, Feature, "
                                      "Payload, Variants"),
]

NEXUS_EXAMPLE_FILE = "agonizing-serpens-targets-israeli-tech-higher-ed-sectors.json"   # demo split, not test
NEXUS_EXAMPLE = {
    "source": f"CTINexus demo split ({NEXUS_EXAMPLE_FILE}); gold triplets and gold entity types",
    "text": None,
    "output": {
        "entities": [
            {"id": "{P}E1", "type": "Event", "mention": "destructive cyberattacks"},
            {"id": "{P}E2", "type": "Time", "mention": "January 2023"},
            {"id": "{P}E3", "type": "Time", "mention": "October 2023"},
            {"id": "{P}E4", "type": "Organization", "mention": "education and technology sectors"},
            {"id": "{P}E5", "type": "Location", "mention": "Israel"},
            {"id": "{P}E6", "type": "Attacker", "mention": "attackers"},
            {"id": "{P}E7", "type": "Information", "mention": "sensitive data"},
            {"id": "{P}E8", "type": "Information", "mention": "personally identifiable information (PII)"},
            {"id": "{P}E9", "type": "Information", "mention": "intellectual property"},
            {"id": "{P}E10", "type": "Malware", "mention": "wipers"},
            {"id": "{P}E11", "type": "Malware Characteristic:Behavior", "mention": "cover the attackers' tracks"},
            {"id": "{P}E12", "type": "Malware Characteristic:Behavior", "mention": "render the infected endpoints unusable"},
        ],
        "relations": [
            {"source": "{P}E1", "target": "{P}E2", "relation_type": "began in"},
            {"source": "{P}E1", "target": "{P}E3", "relation_type": "continued as recently as"},
            {"source": "{P}E1", "target": "{P}E4", "relation_type": "targeted"},
            {"source": "{P}E4", "target": "{P}E5", "relation_type": "are located in"},
            {"source": "{P}E6", "target": "{P}E7", "relation_type": "attempted to steal"},
            {"source": "{P}E7", "target": "{P}E8", "relation_type": "includes"},
            {"source": "{P}E7", "target": "{P}E9", "relation_type": "includes"},
            {"source": "{P}E6", "target": "{P}E10", "relation_type": "deployed"},
            {"source": "{P}E10", "target": "{P}E11", "relation_type": "intended to achieve"},
            {"source": "{P}E10", "target": "{P}E12", "relation_type": "intended to achieve"},
        ],
    },
    "thinking": """1. Entities: the attacks ("destructive cyberattacks", Event) and their period ("January 2023",
   "October 2023", Time); the victims ("education and technology sectors", Organization) and their
   country ("Israel", Location); the "attackers" (Attacker); the data ("sensitive data", "personally
   identifiable information (PII)", "intellectual property", Information); the "wipers" (Malware) and
   their two purposes (Malware Characteristic:Behavior).
2. Facts stated by the text: the attacks began in / continued until the two dates and targeted the
   sectors, located in Israel; the attackers attempted to steal the data, which includes PII and
   intellectual property; they deployed wipers, intended to cover their tracks and to render the
   endpoints unusable.
3. Check: each relation is a short predicate from the text, from subject to object; mentions are exact
   substrings; no fact is invented.""",
}


class CTINexusTask:
    name = "ctinexus"
    vocabulary = "CTINexus (entity classes of the CTINexus annotation; open relations)"

    def __init__(self, offline=False, clean=True):
        ex = data_ctinexus.load_file(NEXUS_EXAMPLE_FILE, split="demo")
        self.example = dict(NEXUS_EXAMPLE, text=ex["text"])
        self.offline = offline
        self.clean = clean
        self._sim = None

    def schema_block(self):
        types = "\n".join(f"- {t}: {d}" for t, d in NEXUS_TYPES)
        return f"""Entity types:
{types}

Relations: open vocabulary. "relation_type" is a short predicate taken from the text (e.g. "uses",
"targeted", "exploits", "deploys", "is located in"), going from the subject entity to the object entity."""

    def guidelines(self, prefix, doc=None):
        return [
            "Extract every entity of the listed types that takes part in a fact stated by the text. Use the most "
            "specific type (e.g. \"Indicator:File\", \"Malware Characteristic:Behavior\").",
            "\"mention\" is the name of the entity as written in the text (an exact substring when possible). Do not "
            "create entities for generic words that carry no information.",
            "One relation per fact stated in the text, from subject to object. Do not infer facts that are not "
            "written.",
            "If the same real-world entity reappears (pronoun, synonym, abbreviation), reuse the SAME entity id.",
            f"All entity IDs MUST start with \"{prefix}\" (e.g. {prefix}E1).",
        ]

    output_format = ('one JSON object {"entities": [...], "relations": [...]}. Each entity has "id", "type" and '
                     '"mention". Each relation has "source", "target" and "relation_type".')
    cot_steps = "entities and their types, the facts stated about them, then a check of every relation"

    # ------------------------------------------------------------ chunk -> document graph
    def _similarity(self):
        if self._sim is None:
            from .text_utils import Similarity
            self._sim = Similarity(C.RECONCILE_MODEL, offline=self.offline)
        return self._sim

    def merge(self, chunk_outputs):
        """Reconciliation of the paper (GraphReconcilier.reconcile_graph) followed by the degree-based
        sanitisation (GraphCleaner.dynamic_cleaner), on in-memory graphs."""
        strict = [re.compile(r"^CVE-\d{4}-\d+$", re.I), re.compile(r"^(UNC|APT|FIN)\d+$", re.I)]
        sim = self._similarity()
        nodes, local2global, surface, edges, seen = [], {}, {}, [], set()
        for ci, parsed in enumerate(chunk_outputs):
            if not isinstance(parsed, dict):
                continue
            for e in parsed.get("entities", []) or []:
                mention, typ, lid = str(e.get("mention") or "").strip(), str(e.get("type") or "Unknown"), e.get("id")
                if not mention or not lid:
                    continue
                ml, is_strict = mention.lower(), any(r.search(mention) for r in strict)
                match = None
                for g in nodes:
                    if g["type"] != typ:
                        continue
                    if ml in g["_lower"]:
                        match = g
                    elif not (is_strict or g["_strict"]):
                        tau = C.RECONCILE_TAU_MALWARE if typ == "Malware" else C.RECONCILE_TAU
                        if sim(ml, g["mentions"][0].lower()) >= tau:   # first mention, as in the original
                            match = g
                    if match:
                        break
                if match is None:
                    match = {"id": f"G{len(nodes) + 1}", "type": typ, "mentions": [], "_lower": set(), "_strict": is_strict}
                    nodes.append(match)
                if mention not in match["mentions"]:
                    match["mentions"].append(mention)
                match["_lower"].add(ml)
                local2global[(ci, lid)] = match["id"]
                surface[(ci, lid)] = mention
            for r in parsed.get("relations", []) or []:
                a, b = local2global.get((ci, r.get("source"))), local2global.get((ci, r.get("target")))
                rel = str(r.get("relation_type") or "").strip()
                if a and b and rel and (a, rel.lower(), b) not in seen:
                    seen.add((a, rel.lower(), b))
                    edges.append({"source": a, "target": b, "relation": rel, "chunk": ci,
                                  "source_surface": surface.get((ci, r.get("source"))),
                                  "target_surface": surface.get((ci, r.get("target")))})
        for g in nodes:
            g.pop("_lower"), g.pop("_strict")
        removed = []
        if self.clean:
            deg = {}
            for e in edges:
                deg[e["source"]] = deg.get(e["source"], 0) + 1
                deg[e["target"]] = deg.get(e["target"], 0) + 1
            removed = [g["id"] for g in nodes if deg.get(g["id"], 0) > C.CLEANER_MAX_DEGREE or deg.get(g["id"], 0) == 0]
            nodes = [g for g in nodes if g["id"] not in removed]
            edges = [e for e in edges if e["source"] not in removed and e["target"] not in removed]
        by_id = {g["id"]: g for g in nodes}
        triples = [{"subject": by_id[e["source"]]["mentions"][0], "relation": e["relation"],
                    "object": by_id[e["target"]]["mentions"][0],
                    "subject_surface": e["source_surface"], "object_surface": e["target_surface"],
                    "subject_mentions": by_id[e["source"]]["mentions"],
                    "object_mentions": by_id[e["target"]]["mentions"],
                    "subject_type": by_id[e["source"]]["type"], "object_type": by_id[e["target"]]["type"]}
                   for e in edges]
        return {"nodes": nodes, "edges": edges, "triples": triples,
                "merge_stats": {"removed_by_cleaner": len(removed), "similarity_backend": sim.backend}}


def make_task(name, **kw):
    if name == "chronocti":
        return ChronoCTITask(oracle_techniques=kw.get("oracle", False), prompt_version=kw.get("prompt_version", 1))
    if name == "ctinexus":
        return CTINexusTask(offline=kw.get("offline", False), clean=kw.get("clean", True))
    raise ValueError(name)


def example_json(task, prefix):
    return json.dumps(task.example["output"], indent=2, ensure_ascii=False).replace("{P}", prefix)
