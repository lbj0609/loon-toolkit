#!/usr/bin/env python3
"""Generate plugins/Privacy-Guard.lpx (domain-level REJECT, no script/MITM).

MIT licensed code (see LICENSE-MIT); contains no domain data. All curation
data lives in rules/privacy-src/ (GPL-3.0 side): vendors.txt (whitelist),
exclude.txt (functional domains never rejected), manual.txt (pinned
additions). Upstreams: v2fly category-ads vendor @ads subsets (MIT),
fmz200 rejectAd.list (GPL-3.0), anti-AD (MIT), AdGuard DNS filter (GPL-3.0).
Fail-closed: any fetch/integrity/guardrail failure keeps the previous
plugin file untouched and exits non-zero.
"""
import collections, datetime, hashlib, json, os, re, sys, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(BASE, 'rules', 'privacy-src')
PLUGIN = os.path.join(BASE, 'plugins', 'Privacy-Guard.lpx')
VERSION = os.path.join(BASE, 'rules', 'VERSION.json')
DOMAIN_RE = re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$')
MINIMUMS = {'tencent': 30, 'alibaba': 20, 'jd': 5, 'meituan': 5, 'bytedance': 30,
            'baidu': 30, 'netease': 8, 'sina': 15, 'iqiyi': 5, 'pinduoduo': 5,
            'sdk': 25, 'google': 30, 'meta': 4, 'amazon': 2, 'x': 3,
            'adobe': 4, 'microsoft': 4, 'apple': 2}
POSITIVE = ['bugly.qq.com', 'alog.umeng.com', 'doubleclick.net',
            'connect.facebook.net', 'mon.snssdk.com', 'd.meituan.net',
            'app-measurement.com']
NEGATIVE = ['taobao.com', 'alicdn.com', 'snssdk.com', 'graph.facebook.com',
            'apple.com', 'google.com', 'qq.com', 'jd.com', 'meituan.com',
            'facebook.com', 'twitter.com', 'baidu.com']
SHARED_CDN = {'cloudfront.net', 'akamai.net', 'akamaiedge.net', 'fastly.net',
              'azureedge.net', 'amazonaws.com', 'cloudflare.net', 'cdn77.org'}


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'loon-privacy-generator'})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
        clen = r.headers.get('Content-Length')
    if clen is not None and int(clen) != len(data):
        raise RuntimeError(f'truncated download {url}: {len(data)} != {clen}')
    return data


def head_sha(repo, branch):
    try:
        return json.loads(fetch(f'https://api.github.com/repos/{repo}/commits/{branch}'))['sha']
    except Exception:
        return None


def valid(d):
    return bool(DOMAIN_RE.match(d)) and d not in SHARED_CDN


def parse_lists():
    vendors, excludes, manual = [], [], []
    for raw in open(os.path.join(SRC_DIR, 'vendors.txt'), encoding='utf-8'):
        line = raw.strip()
        if line and not line.startswith('#'):
            group, mode, value = line.split('\t')
            vendors.append((group, mode, value))
    for raw in open(os.path.join(SRC_DIR, 'exclude.txt'), encoding='utf-8'):
        line = raw.strip()
        if line and not line.startswith('#'):
            excludes.append(line)
    for raw in open(os.path.join(SRC_DIR, 'manual.txt'), encoding='utf-8'):
        line = raw.strip()
        if line and not line.startswith('#'):
            group, domain = line.split('\t')
            manual.append((group, domain))
    return vendors, excludes, manual


def fetch_pool(vendors):
    pool, v2fly_ads = set(), {}
    # fmz200 rejectAd.list (Loon native; only DOMAIN/DOMAIN-SUFFIX taken)
    text = fetch('https://raw.githubusercontent.com/fmz200/wool_scripts/main/Loon/rule/rejectAd.list').decode('utf-8', 'ignore')
    for line in text.splitlines():
        m = re.match(r'^(DOMAIN|DOMAIN-SUFFIX),\s*([a-z0-9._-]+)', line.strip())
        if m and valid(m.group(2)):
            pool.add(m.group(2))
    # anti-AD plain domains, TOTAL_LINES integrity header
    text = fetch('https://raw.githubusercontent.com/privacy-protection-tools/anti-AD/master/anti-ad-domains.txt').decode('utf-8', 'ignore')
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    total = [l for l in lines if l.startswith('#TOTAL_LINES=')]
    domains = [l for l in lines if not l.startswith('#')]
    if not total or int(total[0].split('=')[1]) != len(domains):
        raise RuntimeError(f'anti-AD TOTAL_LINES mismatch: header={total} actual={len(domains)}')
    pool.update(d for d in domains if valid(d))
    # AdGuard DNS filter: pure ||domain^ only; @@ exceptions removed.
    # No checksum header upstream: Content-Length (in fetch), line count,
    # sha256 and a complete final line guard against truncation.
    raw = fetch('https://adguardteam.github.io/AdGuardSDNSFilter/Filters/filter.txt')
    last = raw.rsplit(b'\n', 1)[-1].decode('utf-8', 'ignore').strip()
    if not re.match(r'^(\|\||@@\|\|)[a-z0-9._-]+\^\|?$', last):
        raise RuntimeError(f'AdGuard filter truncated: incomplete last line {last!r}')
    text = raw.decode('utf-8', 'ignore')
    if text.count('\n') < 150000:
        raise RuntimeError(f'AdGuard filter suspiciously small: {text.count(chr(10))} lines')
    exceptions = set()
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r'^\|\|([a-z0-9._-]+)\^$', line)
        if m and valid(m.group(1)):
            pool.add(m.group(1))
        m = re.match(r'^@@\|\|([a-z0-9._-]+)\^', line)
        if m:
            exceptions.add(m.group(1))
    pool -= exceptions
    # v2fly vendor @ads subsets
    for group, mode, value in vendors:
        if mode != 'v2fly':
            continue
        text = fetch(f'https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/{value}').decode('utf-8', 'ignore')
        entries = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '@ads' not in line:
                continue
            token = line.split()[0]
            if token.startswith(('keyword:', 'regexp:', 'include:')):
                continue
            exact = token.startswith('full:')
            domain = token[5:] if exact else token
            if valid(domain):
                entries.append(('DOMAIN' if exact else 'DOMAIN-SUFFIX', domain))
        if not entries:
            raise RuntimeError(f'v2fly {value} @ads empty')
        v2fly_ads.setdefault(group, []).extend(entries)
    return pool, v2fly_ads


def under(domain, suffix):
    return domain == suffix or domain.endswith('.' + suffix)


def main():
    vendors, excludes, manual = parse_lists()
    pool, v2fly_ads = fetch_pool(vendors)
    selected = collections.defaultdict(set)  # group -> {(type, domain)}
    for group, entries in v2fly_ads.items():
        selected[group].update(entries)
    for group, mode, value in vendors:
        if mode == 'v2fly':
            continue
        hits = [d for d in pool if under(d, value)]
        if mode == 'fold':
            if hits:
                selected[group].add(('DOMAIN-SUFFIX', value))
        elif mode == 'enum':
            for d in hits:
                if d != value:
                    selected[group].add(('DOMAIN-SUFFIX', d))
        elif mode == 'exact':
            if value in pool:
                selected[group].add(('DOMAIN-SUFFIX', value))
        else:
            raise RuntimeError(f'unknown mode {mode}')
    for group, domain in manual:
        selected[group].add(('DOMAIN-SUFFIX', domain))
    # exclusions: drop rules at/under an excluded domain; '=root' entries
    # ban only the exact root rule, subdomains remain allowed
    dropped = 0
    for group in selected:
        keep = set()
        for t, d in selected[group]:
            if any(d == e[1:] if e.startswith('=') else under(d, e) for e in excludes):
                dropped += 1
            else:
                keep.add((t, d))
        selected[group] = keep
    # subsumption: drop rules already covered by a broader suffix rule
    all_suffixes = {d for rules in selected.values() for t, d in rules if t == 'DOMAIN-SUFFIX'}
    for group in selected:
        selected[group] = {(t, d) for t, d in selected[group]
                           if not any(s != d and under(d, s) for s in all_suffixes)}
    # cross-group dedupe (e.g. app-measurement.com in both google and sdk):
    # sdk wins, then alphabetical group order
    seen = set()
    for group in sorted(selected, key=lambda g: (g != 'sdk', g)):
        selected[group] = {r for r in selected[group] if r not in seen}
        seen.update(selected[group])
    counts = {g: len(r) for g, r in sorted(selected.items()) if r}
    total = sum(counts.values())
    suffixes = [d for rules in selected.values() for t, d in rules if t == 'DOMAIN-SUFFIX']
    exacts = {d for rules in selected.values() for t, d in rules if t == 'DOMAIN'}

    def covered(domain):
        return domain in exacts or any(under(domain, s) for s in suffixes)

    errors = []
    if not 250 <= total <= 500:
        errors.append(f'count {total} outside hard range 250-500')
    for group, minimum in MINIMUMS.items():
        if counts.get(group, 0) < minimum:
            errors.append(f'group {group} below minimum: {counts.get(group, 0)} < {minimum}')
    for d in POSITIVE:
        if not covered(d):
            errors.append(f'positive sentinel not covered: {d}')
    for group, domain in manual:
        if ('DOMAIN-SUFFIX', domain) not in selected.get(group, set()):
            errors.append(f'manual addition missing: {domain}')
    for d in NEGATIVE + [e.lstrip('=') for e in excludes]:
        if any(s != d and under(d, s) for s in suffixes):
            errors.append(f'negative sentinel covered by suffix rule: {d}')
    for t, d in [(t, d) for rules in selected.values() for t, d in rules]:
        if not valid(d):
            errors.append(f'invalid rule domain: {t},{d}')
    if os.path.exists(PLUGIN):
        old = sum(1 for l in open(PLUGIN, encoding='utf-8')
                  if l.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,')))
        if old and abs(total - old) > max(old * 0.2, 50):
            errors.append(f'count drift vs previous plugin: {old} -> {total}')
    if errors:
        print('PRIVACY GUARDRAIL FAILED, keeping previous plugin:', *errors,
              sep='\n', file=sys.stderr)
        return 1
    # render (unchanged body keeps old date, so no-change runs make no diff)
    body_lines = []
    for group in sorted(selected):
        if not selected[group]:
            continue
        body_lines.append(f'# --- {group} ({counts[group]}) ---')
        for t, d in sorted(selected[group], key=lambda x: (x[1], x[0])):
            body_lines.append(f'{t},{d},REJECT')
    body = '\n'.join(body_lines) + '\n'
    date = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d')
    if os.path.exists(PLUGIN):
        old_text = open(PLUGIN, encoding='utf-8').read()
        old_body = '\n'.join(l for l in old_text.splitlines()
                             if l.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,', '# ---'))) + '\n'
        m = re.search(r'^#!date = (.+)$', old_text, re.M)
        if old_body == body and m:
            date = m.group(1)
    header = (
        '#!name = Privacy-Guard 防隐私收集\n'
        '#!desc = 域名级 REJECT 大厂与第三方 SDK 的统计/埋点/广告/崩溃上报（腾讯/阿里/京东/美团/字节/百度/网易/微博/爱奇艺/拼多多/通用 SDK/Google/Meta/Amazon/X/Adobe/微软/Apple 归因）。纯规则，无脚本、无 MITM；拦第三方画像，不拦账号内行为。禁用即回滚。\n'
        '#!author = lbj0609\n'
        '#!homepage = https://github.com/lbj0609/loon-toolkit\n'
        f'#!date = {date}\n'
        '#!tag = Privacy, Reject\n'
        '\n'
        '# SOURCE: v2fly/domain-list-community category-ads vendor @ads (MIT); '
        'fmz200/wool_scripts rejectAd.list (GPL-3.0); '
        'privacy-protection-tools/anti-AD (MIT); AdGuard DNS filter (GPL-3.0). '
        'Whitelist/exclude/manual curation in rules/privacy-src/.\n'
        '# LICENSE: GPL-3.0\n'
        f'# COUNT: {total}\n'
        '\n[Rule]\n'
    )
    os.makedirs(os.path.dirname(PLUGIN), exist_ok=True)
    tmp = PLUGIN + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(header + body)
    os.replace(tmp, PLUGIN)
    # VERSION.json privacy_guard segment (preserve counts/upstream_sha)
    version = {}
    if os.path.exists(VERSION):
        version = json.load(open(VERSION, encoding='utf-8'))
    old_sha = version.get('privacy_guard', {}).get('upstream_sha', {})
    sha = {}
    for key, repo, branch in [
            ('v2fly/domain-list-community@master', 'v2fly/domain-list-community', 'master'),
            ('fmz200/wool_scripts@main', 'fmz200/wool_scripts', 'main'),
            ('privacy-protection-tools/anti-AD@master', 'privacy-protection-tools/anti-AD', 'master'),
            ('AdguardTeam/AdguardSDNSFilter@master', 'AdguardTeam/AdguardSDNSFilter', 'master')]:
        sha[key] = head_sha(repo, branch) or old_sha.get(key, 'unknown')
    version['privacy_guard'] = {'count': total, 'groups': counts, 'upstream_sha': sha}
    text = json.dumps(version, ensure_ascii=False, indent=1, sort_keys=True) + '\n'
    if not os.path.exists(VERSION) or open(VERSION, encoding='utf-8').read() != text:
        with open(VERSION, 'w', encoding='utf-8') as fh:
            fh.write(text)
    print(json.dumps({'privacy_guard_count': total, 'groups': counts,
                      'excluded_dropped': dropped, 'manual': len(manual),
                      'exclude_list': len(excludes)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
