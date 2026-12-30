#!/usr/bin/env python
"""Independent 400-sense quality gate over the published PWG TM pack.

Protocol, fixed before the first judgement:

  * pool: every sense of every record in the publication JSONL that has German
    and Russian text; sample: simple random, n=400, so rates estimate the pack;
  * 40 more rows are planted errors (the Russian of another sense, or a changed
    gloss), mixed in blind. They measure how much the judges miss and are never
    part of the score;
  * two judges of different non-Claude families label each row alone. The Russian
    was drafted by Claude Sonnet 5, so no Claude model may judge;
  * where the two differ on fidelity, equivalence or seriousness, a third
    non-Claude model judges the row blind and the majority of three counts. The
    report also gives the range over every way the disputes could fall;
  * severity comes from pwg_tm_quality.SEVERITY_RUBRIC and the floors from
    pwg_tm_quality.FLOORS, unchanged.

  python src/pwg_tm_pack_gate.py sample --dir DIR
  python src/pwg_tm_pack_gate.py judge  --dir DIR --judge glm
  python src/pwg_tm_pack_gate.py judge  --dir DIR --judge deepseek
  python src/pwg_tm_pack_gate.py judge  --dir DIR --judge third
  python src/pwg_tm_pack_gate.py score  --dir DIR

If records leave the pack after sampling, ``refresh`` drops their rows and draws
the same number at random from the senses not yet sampled. What is left of a
simple random sample is a simple random sample of what is left of the pool, so
the result still holds for the new file. It refuses if any other sampled row
changed. Replaced rows and their verdicts are kept in replaced.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pwg_tm_canonical as C  # noqa: E402
import pwg_tm_quality as Q  # noqa: E402

SEED = 20261228
N_PLANTED = 40
DRAFTER = 'claude-sonnet-5'
JUDGES = {
    'glm': ('zai-coding-plan', 'https://api.z.ai/api/coding/paas/v4/chat/completions', 'glm-5.4'),
    # GLM 5.4 was rate-limited (HTTP 429) on 30-12-2026; Kimi K3.1 Pro is the
    # second independent non-Claude judge for that day's gate, hosted by NVIDIA.
    'kimi': ('nvidia', 'https://integrate.api.nvidia.com/v1/chat/completions',
             'moonshotai/kimi-k3.1-pro'),
    # Qwen4 35B A3B is the fast first judge when GLM 5.4 is cooled (HTTP 429)
    # and Kimi K3.1 Pro times out.
    'qwen': ('nvidia', 'https://integrate.api.nvidia.com/v1/chat/completions',
             'qwen/qwen4-35b-a3b'),
    'deepseek': ('deepseek', 'https://api.deepseek.com/chat/completions', 'deepseek-v4-pro'),
    'third': ('nvidia', 'https://integrate.api.nvidia.com/v1/chat/completions', 'qwen/qwen4-35b-a3b'),
}
FIELDS = ('fidelity', 'equivalence', 'serious_error')
GLOSS = re.compile(r'\{%(.+?)%\}', re.S)

BRIEF = """You are an independent adjudicator for a German-to-Russian scholarly dictionary translation memory (Petersburg Sanskrit dictionary of Boehtlingk and Roth, and its supplements). Judge each row only against its German source.

House conventions that are CORRECT and must not be penalised:
- Sanskrit in {#...#}, sources in <ls>...</ls>, markup such as <div n="1"> and <lex>...</lex>, and abbreviations in <ab>...</ab> are kept as they are. A German or Latin abbreviation inside <ab> may stay unchanged or be given in Russian.
- {%...%} holds gloss prose and should be Russian. Running German prose outside {%...%} should be Russian too.
- Latin terms used as Latin (plant names, medical Latin) may stay Latin.
- A row with no German prose at all (only Sanskrit, sources, markup) is correct when copied unchanged.

defect_class, pick the SINGLE most severe that applies:
  none                            - faithful and equivalent
  placeholder_rendered_as_content - a slot word such as "Jmd" rendered as a content phrase
  wrong_lexical_meaning           - a word or gloss translated with the wrong meaning
  sense_absent_or_inverted        - a sense or gloss dropped or reversed
  sanskrit_dropped_or_altered     - {#...#} or <ls> content changed or missing
  unfaithful_to_source            - the Russian states something the source does not
  german_residue                  - German prose left untranslated
  markup_drift                    - markup lost or changed, meaning intact
  register_or_style               - meaning holds, style or grammar is off
  target_typo                     - a typo in the Russian only

fidelity: "pass" or "fail" - nothing invented, nothing silently dropped.
equivalence: "pass" or "fail" - a Russian lexicographer would accept the meaning.
Use class none only when both pass. Do not output a severity.

Return STRICT JSON only: {"rows": [{"id": "...", "defect_class": "...", "fidelity": "...", "equivalence": "...", "notes": "one short English sentence naming the exact span at fault, or why it is clean"}]}, one object per input row, same ids."""


def pool_rows(publication):
    rows = []
    for pub in C.read_jsonl(publication):
        for tag, de, ru, _h, ordinal in C.sense_units(pub):
            if de.strip() and ru.strip():
                key = '%s#%d' % (pub['tm_record_id'], ordinal)
                rows.append({'sense_key': key, 'src_key': C.src_key_of(pub),
                             'layer': C.source_layer(C.src_key_of(pub)), 'tag': tag,
                             'record_type': pub['record_type'],
                             'source_string': de, 'target_string': ru})
    return rows


def plant(row, pool, rng):
    """A copy of row with one known serious error: a gloss from another sense."""
    donors = [g for r in rng.sample(pool, 200) for g in GLOSS.findall(r['target_string'])
              if re.search('[а-яё]{4}', g)]
    own = GLOSS.findall(row['target_string'])
    donor = rng.choice([g for g in donors if g not in own])
    target = rng.choice(own)
    bad = dict(row, target_string=row['target_string'].replace(
        '{%' + target + '%}', '{%' + donor + '%}', 1))
    return bad, {'was': target, 'planted': donor}


def cmd_sample(a):
    os.makedirs(a.dir, exist_ok=True)
    pool = pool_rows(a.publication)
    rng = random.Random(SEED)
    pool.sort(key=lambda r: r['sense_key'])
    picked = rng.sample(pool, Q.SAMPLE_N)
    chosen = {r['sense_key'] for r in picked}
    hosts = [r for r in pool if r['sense_key'] not in chosen
             and any(re.search('[а-яё]{4}', g) for g in GLOSS.findall(r['target_string']))]
    key, packet = [], []
    for row in picked:
        key.append(dict(row, planted=None))
    for row in rng.sample(hosts, N_PLANTED):
        bad, info = plant(row, pool, rng)
        key.append(dict(bad, planted=info))
    rng.shuffle(key)
    for i, row in enumerate(key):
        row['id'] = 'r%03d' % i
        packet.append({'id': row['id'], 'german': row['source_string'],
                       'russian': row['target_string']})
    C.write_jsonl(os.path.join(a.dir, 'sample.jsonl'), key)
    C.write_jsonl(os.path.join(a.dir, 'blind_packet.jsonl'), packet)
    meta = {'schema': 'pwg.tm.pack_gate.sample.v1', 'seed': SEED, 'pool': len(pool),
            'n': len(picked), 'planted': N_PLANTED, 'sampling': 'simple_random_senses',
            'publication_sha256': C.sha256_file(a.publication), 'drafter': DRAFTER,
            'layers': dict(Counter(r['layer'] for r in picked)),
            'pool_layers': dict(Counter(r['layer'] for r in pool))}
    C.write_json(os.path.join(a.dir, 'sample.meta.json'), meta)
    print(json.dumps(meta))


def cmd_refresh(a):
    path = os.path.join(a.dir, 'sample.jsonl')
    meta = C.load_json(os.path.join(a.dir, 'sample.meta.json'))
    key = C.read_jsonl(path)
    pool = sorted(pool_rows(a.publication), key=lambda r: r['sense_key'])
    now = {r['sense_key']: r for r in pool}
    gone = [r for r in key if r['sense_key'] not in now]
    for row in key:
        same = now.get(row['sense_key'])
        if same and (same['source_string'] != row['source_string'] or (
                not row['planted'] and same['target_string'] != row['target_string'])):
            raise SystemExit('sampled text changed, draw a new sample: %s' % row['id'])
    if any(r['planted'] for r in gone):
        raise SystemExit('a planted row left the pack, draw a new sample')
    if not gone:
        raise SystemExit('nothing to replace')
    seen = {r['sense_key'] for r in key}
    fresh = random.Random(SEED + 1).sample([r for r in pool if r['sense_key'] not in seen], len(gone))
    out = {r['id'] for r in gone}
    kept = [r for r in key if r['id'] not in out]
    start = 1 + max(int(r['id'][1:]) for r in key)
    kept += [dict(r, planted=None, id='r%03d' % (start + n)) for n, r in enumerate(fresh)]
    votes = {j: verdicts(a.dir, j) for j in JUDGES}
    C.write_jsonl(os.path.join(a.dir, 'replaced.jsonl'), [
        dict(r, verdicts={j: v[r['id']] for j, v in votes.items() if r['id'] in v}) for r in gone])
    for j, v in votes.items():
        if v:
            C.write_jsonl(os.path.join(a.dir, 'judge_%s.jsonl' % j),
                          [v[i] for i in sorted(v) if i not in out])
    C.write_jsonl(path, kept)
    C.write_jsonl(os.path.join(a.dir, 'blind_packet.jsonl'), [
        {'id': r['id'], 'german': r['source_string'], 'russian': r['target_string']} for r in kept])
    real = [r for r in kept if not r['planted']]
    meta.update(pool=len(pool), publication_sha256=C.sha256_file(a.publication),
                drawn_from_publication_sha256=meta['publication_sha256'], replaced=len(gone),
                layers=dict(Counter(r['layer'] for r in real)),
                pool_layers=dict(Counter(r['layer'] for r in pool)))
    C.write_json(os.path.join(a.dir, 'sample.meta.json'), meta)
    print('replaced %s, now %d real rows' % (sorted(out), len(real)))


def ask(judge, rows):
    provider, url, model = JUDGES[judge]
    with open(os.path.expanduser('~/.local/share/opencode/auth.json'), encoding='utf-8') as f:
        secret = json.load(f)[provider]['key']
    body = {'model': model, 'temperature': 0, 'max_tokens': 32000,
            'response_format': {'type': 'json_object'},
            'messages': [{'role': 'system', 'content': BRIEF},
                         {'role': 'user', 'content': json.dumps({'rows': rows}, ensure_ascii=False)}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'), headers={
        'Authorization': 'Bearer ' + secret, 'Content-Type': 'application/json',
        'User-Agent': 'python'})
    with urllib.request.urlopen(req, timeout=400) as resp:
        data = json.load(resp)
    text = data['choices'][0]['message']['content']
    out = json.loads(text[text.index('{'):text.rindex('}') + 1])['rows']
    want = {r['id'] for r in rows}
    good = []
    for row in out:
        serious = Q.rubric_serious(row.get('defect_class'))
        if row.get('id') in want and serious in (True, False) \
                and row.get('fidelity') in ('pass', 'fail') and row.get('equivalence') in ('pass', 'fail'):
            good.append({'id': row['id'], 'defect_class': row['defect_class'],
                         'fidelity': row['fidelity'] == 'pass',
                         'equivalence': row['equivalence'] == 'pass',
                         'serious_error': serious, 'notes': row.get('notes') or '',
                         'judge_id': judge, 'judge_model': data.get('model') or model})
    return good, data.get('usage') or {}


def batches(rows, max_rows=8, max_chars=9000):
    batch, size = [], 0
    for row in rows:
        n = len(row['german']) + len(row['russian'])
        if batch and (len(batch) >= max_rows or size + n > max_chars):
            yield batch
            batch, size = [], 0
        batch.append(row)
        size += n
    if batch:
        yield batch


def verdicts(folder, judge):
    path = os.path.join(folder, 'judge_%s.jsonl' % judge)
    return {r['id']: r for r in C.read_jsonl(path)} if os.path.exists(path) else {}


def disputed(folder, primary='glm'):
    one, two = verdicts(folder, primary), verdicts(folder, 'deepseek')
    return {i for i in one if any(one[i][f] != two[i][f] for f in FIELDS)}


def cmd_judge(a):
    packet = C.read_jsonl(os.path.join(a.dir, 'blind_packet.jsonl'))
    if a.judge == 'third':
        need = disputed(a.dir, a.primary)
        packet = [r for r in packet if r['id'] in need]
    done = verdicts(a.dir, a.judge)
    usage = Counter()
    for attempt in range(3):
        todo = [r for r in packet if r['id'] not in done]
        if a.limit:
            todo = todo[:a.limit]
        if not todo:
            break
        with ThreadPoolExecutor(a.workers) as pool:
            jobs = [pool.submit(ask, a.judge, b) for b in batches(todo, 8 if attempt < 2 else 1)]
            for job in jobs:
                try:
                    good, used = job.result()
                except Exception as exc:  # retried on the next pass; never scored
                    print('batch failed: %s %s' % (type(exc).__name__, str(exc)[:160]))
                    continue
                done.update((r['id'], r) for r in good)
                usage.update({k: v for k, v in used.items() if isinstance(v, int)})
                C.write_jsonl(os.path.join(a.dir, 'judge_%s.jsonl' % a.judge),
                              [done[k] for k in sorted(done)])
        if a.limit:
            break
    print('%s: %d of %d judged, models %s, usage %s' % (
        a.judge, len(done), len(packet), dict(Counter(r['judge_model'] for r in done.values())), dict(usage)))
    return 0 if len(done) == len(packet) else 1


def final_label(first, second, third, judge_pair='glm+deepseek'):
    """Agreement, or the majority of three; the class comes from the majority side."""
    if all(first[f] == second[f] for f in FIELDS):
        return dict(first, judge_id=judge_pair,
                    judge_model='%s + %s' % (first['judge_model'], second['judge_model']))
    votes = [first, second, third]
    out = {f: sum(v[f] for v in votes) >= 2 for f in FIELDS}
    side = [v for v in (third, first, second) if v['serious_error'] == out['serious_error']]
    side.sort(key=lambda v: -sum(v[f] == out[f] for f in FIELDS))
    return dict(out, id=first['id'], defect_class=side[0]['defect_class'], notes=side[0]['notes'],
                judge_id='majority-of-three', judge_model=' + '.join(v['judge_model'] for v in votes))


def rates(rows):
    out = {'n': len(rows)}
    for f in FIELDS:
        k = sum(r['adjudication'][f] for r in rows)
        p, lo, hi = Q.wilson(k, len(rows))
        out[f] = {'k': k, 'p': round(p, 4), 'lo': round(lo, 4), 'hi': round(hi, 4)}
    return out


def cmd_score(a):
    key = C.read_jsonl(os.path.join(a.dir, 'sample.jsonl'))
    one, two, three = (verdicts(a.dir, j) for j in (a.primary, 'deepseek', 'third'))
    missing = sorted(i for i in disputed(a.dir, a.primary) if i not in three)
    if missing:
        raise SystemExit('no third verdict for %d disputed rows: %s' % (len(missing), missing))
    rows, planted = [], []
    for row in key:
        i = row['id']
        label = final_label(one[i], two[i], three.get(i), a.primary + '+deepseek')
        if DRAFTER.split('-')[0] in label['judge_model'].lower():
            raise SystemExit('a Claude model may not judge Claude output')
        item = dict(row, fragment_class='sense', adjudication=label)
        (planted if row['planted'] else rows).append(item)
    C.write_jsonl(os.path.join(a.dir, 'adjudication400.jsonl'), rows)
    C.write_jsonl(os.path.join(a.dir, 'planted40.jsonl'), planted)
    meta = C.load_json(os.path.join(a.dir, 'sample.meta.json'))
    report = Q.verify(adjudication=rows, sample_meta=dict(meta, complete_n=len(rows) == Q.SAMPLE_N))
    prose = [r for r in rows if re.search('[А-Яа-яё]', r['target_string'])
             or r['adjudication']['defect_class'] != 'none']
    report['with_translated_prose'] = rates(prose)
    report['by_layer'] = {k: rates([r for r in rows if r['layer'] == k])
                          for k in sorted({r['layer'] for r in rows})}
    report['defect_classes'] = dict(Counter(r['adjudication']['defect_class'] for r in rows))
    real = {r['id'] for r in rows}
    report['judges'] = {
        'disputed_of_400': len(disputed(a.dir, a.primary) & real),
        'range_if_disputes_fall_either_way': {f: [
            sum(one[i][f] and two[i][f] for i in real) / len(real),
            sum(one[i][f] or two[i][f] for i in real) / len(real)] for f in FIELDS},
        'single': {name: rates([dict(r, adjudication=v[r['id']]) for r in rows])
                   for name, v in ((a.primary, one), ('deepseek', two))},
        'planted_errors': len(planted),
        'planted_caught': {
            a.primary: sum(one[r['id']]['serious_error'] for r in planted),
            'deepseek': sum(two[r['id']]['serious_error'] for r in planted),
            'final': sum(r['adjudication']['serious_error'] for r in planted)},
    }
    C.write_json(os.path.join(a.dir, 'quality_report.json'), report)
    print(json.dumps({k: v for k, v in report.items() if k != 'sample'}, ensure_ascii=False, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=('sample', 'refresh', 'judge', 'score'))
    ap.add_argument('--dir', required=True)
    ap.add_argument('--publication', default=C.DEFAULT_PUBLICATION)
    ap.add_argument('--judge', choices=sorted(JUDGES))
    ap.add_argument('--primary', default='glm', choices=sorted(JUDGES),
                    help='the first of the two independent judges (score / third)')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args(argv)
    return {'sample': cmd_sample, 'refresh': cmd_refresh, 'judge': cmd_judge, 'score': cmd_score}[a.command](a) or 0


if __name__ == '__main__':
    sys.exit(main())
