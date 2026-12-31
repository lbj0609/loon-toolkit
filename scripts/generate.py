#!/usr/bin/env python3
"""Generate Loon rule lists from upstream sources. MIT licensed (see LICENSE-MIT).
Fetches upstream main/release heads, records SHAs, applies guardrails
(count change > max(20%, 50) vs existing rules/ fails), sentinel checks,
and only replaces rules/ on success (failure keeps previous version)."""
import os, re, shutil, json, collections, datetime, sys, tarfile, tempfile, urllib.request, io
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(BASE,'rules')
WORK=tempfile.mkdtemp(prefix='loon-rules-'); SRC=os.path.join(WORK,'src'); os.makedirs(SRC)
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'loon-rules-generator'})
    with urllib.request.urlopen(req,timeout=120) as r: return r.read()
def head_sha(repo,branch):
    data=json.loads(fetch(f'https://api.github.com/repos/{repo}/commits/{branch}'))
    return data['sha']
SHA={}
try:
    SHA['v2fly/domain-list-community@master']=head_sha('v2fly/domain-list-community','master')
    SHA['Loyalsoldier/surge-rules@release']=head_sha('Loyalsoldier/surge-rules','release')
    SHA['Loyalsoldier/geoip@release']=head_sha('Loyalsoldier/geoip','release')
    SHA['VPSDance/ai-proxy-rules@main']=head_sha('VPSDance/ai-proxy-rules','main')
    # DLC tarball at locked SHA
    blob=fetch(f"https://codeload.github.com/v2fly/domain-list-community/tar.gz/{SHA['v2fly/domain-list-community@master']}")
    dlc_root=os.path.realpath(os.path.join(SRC,'dlc'))
    with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as tf:
        for m in tf.getmembers():
            parts=m.name.split('/',1)
            if len(parts)==2 and parts[1].startswith('data/') and m.isfile():
                dest=os.path.realpath(os.path.join(SRC,'dlc',parts[1]))
                if os.path.commonpath([dest,dlc_root])!=dlc_root:
                    raise RuntimeError(f'DLC tarball path traversal blocked: {m.name}')
                os.makedirs(os.path.dirname(dest),exist_ok=True)
                open(dest,'wb').write(tf.extractfile(m).read())
    files_map={
      'proxy.txt':f"https://raw.githubusercontent.com/Loyalsoldier/surge-rules/{SHA['Loyalsoldier/surge-rules@release']}/ruleset/proxy.txt",
      'gfw.txt':f"https://raw.githubusercontent.com/Loyalsoldier/surge-rules/{SHA['Loyalsoldier/surge-rules@release']}/ruleset/gfw.txt",
      'private.txt':f"https://raw.githubusercontent.com/Loyalsoldier/surge-rules/{SHA['Loyalsoldier/surge-rules@release']}/ruleset/private.txt",
      'telegramcidr.txt':f"https://raw.githubusercontent.com/Loyalsoldier/surge-rules/{SHA['Loyalsoldier/surge-rules@release']}/ruleset/telegramcidr.txt",
      'cn-ip.txt':f"https://raw.githubusercontent.com/Loyalsoldier/geoip/{SHA['Loyalsoldier/geoip@release']}/surge/cn.txt",
      'ai-cn.list':f"https://raw.githubusercontent.com/VPSDance/ai-proxy-rules/{SHA['VPSDance/ai-proxy-rules@main']}/rules/loon/cn.list",
      'ai-global.list':f"https://raw.githubusercontent.com/VPSDance/ai-proxy-rules/{SHA['VPSDance/ai-proxy-rules@main']}/rules/loon/global.list",
    }
    for name,url in files_map.items():
        data=fetch(url)
        if len(data)<100: raise RuntimeError(f'upstream {name} too small')
        open(os.path.join(SRC,name),'wb').write(data)
except Exception as e:
    print(f'FETCH FAILED, keeping previous rules: {e}',file=sys.stderr); sys.exit(1)
DLC=os.path.join(SRC,'dlc','data')
NOW=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M CST')
stats=collections.Counter()
DLC_NAME=re.compile(r'^[a-z0-9][a-z0-9._!\-]*$')
def parse_dlc(name, exclude_includes=(), stack=()):
    """return list of (type,domain,is_cn); strict: missing/cycle raises"""
    if not DLC_NAME.match(name): raise RuntimeError(f'DLC category/include name not whitelisted: {name!r}')
    if name in stack: raise RuntimeError(f'DLC include cycle: {" -> ".join(stack+(name,))}')
    out=[]
    path=os.path.join(DLC,name)
    if not os.path.exists(path): raise RuntimeError(f'DLC required category/include missing: {name}')
    for raw in open(path,encoding='utf-8',errors='ignore'):
        line=raw.strip()
        if not line or line.startswith('#'): continue
        if line.startswith('include:'):
            inc=line[8:].split()[0]
            if inc in exclude_includes: stats[f'excluded_include:{inc}']+=1; continue
            out+=parse_dlc(inc,exclude_includes,stack+(name,)); continue
        parts=line.split(); token=parts[0]; attrs=[p[1:] for p in parts[1:] if p.startswith('@')]
        is_cn='cn' in attrs
        if token.startswith('keyword:') or token.startswith('regexp:'):
            stats['dropped_keyword_regexp']+=1; continue
        if token.startswith('full:'): out.append(('DOMAIN',token[5:].lower(),is_cn))
        elif token.startswith('domain:'): out.append(('DOMAIN-SUFFIX',token[7:].lower(),is_cn))
        else: out.append(('DOMAIN-SUFFIX',token.lower(),is_cn))
    return out
SHARED_CDN={'cloudfront.net','akamai.net','akamaihd.net','akamaized.net','fastly.net','azureedge.net','amazonaws.com','edgesuite.net','edgekey.net','cdn77.org','b-cdn.net'}
# Broad parent suffixes covering China domains: excluded from ProxyFull per
# audit judgement; precise subdomains needing proxy (e.g. anthropic/openai
# CDN hosts) remain as their own DOMAIN/DOMAIN-SUFFIX entries.
BROAD_PARENT_EXCLUDE={'cloudflare.net','pool.ntp.org','qcomgeo2.com','xtracloud.net'}
INFRA={'one.one.one.one','one.one.one','dns.google','dns.cloudflare.com','cloudflare-dns.com'}
def clean(entries, drop_single_label_except=()):
    s=set()
    for t,d,cn in entries:
        if d in INFRA: stats['dropped_infra']+=1; continue
        if t=='DOMAIN-SUFFIX' and d in SHARED_CDN: stats['dropped_shared_cdn']+=1; continue
        if '.' not in d and d not in drop_single_label_except:
            stats['dropped_single_label']+=1; continue
        s.add((t,d))
    return s
def parse_classical(path):
    out=set()
    for raw in open(path,encoding='utf-8',errors='ignore'):
        line=raw.strip()
        if not line or line.startswith('#'): continue
        p=[x.strip() for x in line.split(',')]
        if p[0] in ('DOMAIN','DOMAIN-SUFFIX'): out.add((p[0],p[1].lower()))
        elif p[0] in ('IP-CIDR','IP-CIDR6'): out.add((p[0],p[1]))
        else: stats[f'dropped_type:{p[0]}']+=1
    return out

IND={'YouTube':'youtube','Google':'google','GitHub':'github','Microsoft':'microsoft','Telegram':'telegram','Meta':'meta','X':'x','Netflix':'netflix','Spotify':'spotify','Discord':'discord','Steam':'steam','PayPal':'paypal','Amazon':'amazon','Cloudflare':'cloudflare','TikTok':'tiktok','Reddit':'reddit','Wikipedia':'wikimedia'}
files={}; sources={}
# independent sets: same-company unified routing, no @cn split
# (@cn entries stay in their company set and follow its policy)
ind_raw={}
for fname,dlc in IND.items():
    e=parse_dlc(dlc); ind_raw[fname]=e
    files[fname]=clean(e); sources[fname]=f'v2fly DLC {dlc} (MIT)'
# difference sets
files['Google']-=files['YouTube']; files['Microsoft']-=files['GitHub']
files['Telegram']|=parse_classical(os.path.join(SRC,'telegramcidr.txt')); sources['Telegram']+=' + Loyalsoldier telegramcidr (GPL-3.0)'
# Apple minus beats
apple_e=parse_dlc('apple',exclude_includes={'beats'})
files['Apple']=clean(apple_e,drop_single_label_except={'apple'}); sources['Apple']='v2fly DLC apple excl. beats (MIT)'
# China
# Manual supplements: domestic services missing from DLC cn (verified
# mainland主体/服务, precise suffix, no overseas coverage).
CHINA_MANUAL={'aliyuncs.com','xigua.com','idlefish.com','tongcheng.com','lingyiwanwu.com','qcloudteo.com'}
china_e=parse_dlc('cn')
china=set()
for t,d,cn in china_e:
    if '.' not in d and d!='cn': stats['china_dropped_wide_tld']+=1; continue
    if d in INFRA: continue
    china.add((t,d))
china|={('DOMAIN-SUFFIX',d) for d in CHINA_MANUAL}
files['China']=china; sources['China']='v2fly DLC cn (MIT) + manual domestic supplements'
# AI
files['AI-CN']=parse_classical(os.path.join(SRC,'ai-cn.list')); sources['AI-CN']='VPSDance ai-proxy-rules cn.list (MIT)'
files['AI-Global']=parse_classical(os.path.join(SRC,'ai-global.list'))-files['AI-CN']; sources['AI-Global']='VPSDance ai-proxy-rules global.list minus AI-CN overlap (MIT)'
# Same-company unification: China must not contain domains that belong to
# a proxy company set (Amazon/Cloudflare/TikTok/AI-Global exact overlaps);
# those follow their company set (proxy), not China direct.
for _other in list(IND)+['AI-Global']:
    _removed=china & files[_other]
    if _removed: stats[f'china_removed_overlap:{_other}']=len(_removed); china-=_removed
files['China']=china
# Lan
lan=clean(parse_dlc('private'),drop_single_label_except={'lan','local','localhost','internal','home.arpa'})
lan|=parse_classical(os.path.join(SRC,'private.txt'))
for cidr in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','127.0.0.0/8','169.254.0.0/16','100.64.0.0/10']:
    lan.add(('IP-CIDR',cidr))
for cidr in ['::1/128','fe80::/10','fc00::/7']:
    lan.add(('IP-CIDR6',cidr))
files['Lan']=lan; sources['Lan']='v2fly DLC private (MIT) + Loyalsoldier private.txt (GPL-3.0) + manual RFC1918/CGNAT (lancidr.txt 404 upstream)'
# ChinaIPs (full, incl. IPv6) + ChinaIPs-IPv4 (IPv4-only clients)
files['ChinaIPs']=parse_classical(os.path.join(SRC,'cn-ip.txt')); sources['ChinaIPs']='Loyalsoldier geoip surge/cn.txt (GPL-3.0)'
files['ChinaIPs-IPv4']={(t,d) for t,d in files['ChinaIPs'] if t!='IP-CIDR6'}; sources['ChinaIPs-IPv4']='Loyalsoldier geoip surge/cn.txt IPv4 only (GPL-3.0)'
# ProxyFull / Proxy
proxy_base=parse_classical(os.path.join(SRC,'proxy.txt'))
apple_suffixes={d for t,d in files['Apple'] if t=='DOMAIN-SUFFIX'}
def under(domain,suffixes):
    parts=domain.split('.')
    return any('.'.join(parts[i:]) in suffixes for i in range(len(parts)))
pf=set()
for t,d in proxy_base:
    if t in ('DOMAIN','DOMAIN-SUFFIX') and ('.' not in d or d in INFRA or under(d,apple_suffixes)):
        stats['proxyfull_excluded_apple_infra']+=1; continue
    pf.add((t,d))
pf|=files['AI-Global']
# ProxyFull vs China conflict: drop exact repeats and China subsets;
# parent suffixes covering China domains cannot be split safely -> keep + report
china_suffixes={d for t,d in china if t=='DOMAIN-SUFFIX'}
pf_manual=[]
pf2=set()
for t,d in pf:
    if (t,d) in china: stats['proxyfull_removed_china_exact']+=1; continue
    if t in ('DOMAIN','DOMAIN-SUFFIX') and under(d,china_suffixes) and d not in china_suffixes:
        stats['proxyfull_removed_china_subset']+=1; continue
    if t=='DOMAIN-SUFFIX' and d in SHARED_CDN:
        stats['proxyfull_removed_shared_cdn_parent']+=1; continue
    if t=='DOMAIN-SUFFIX' and d in BROAD_PARENT_EXCLUDE:
        stats['proxyfull_removed_broad_parent']+=1; continue
    if t=='DOMAIN-SUFFIX' and any(x.endswith('.'+d) for _,x in china):
        pf_manual.append(d)
    pf2.add((t,d))
pf=pf2
files['ProxyFull']=pf; sources['ProxyFull']='Loyalsoldier surge-rules proxy.txt (GPL-3.0) excl. Apple/infra/China exact+subset + AI-Global'
# China conflict report: vs independent sets, AI-Global, parent suffixes.
# Handling for all: ordering (independent/AI-Global/Proxy before China) wins;
# China entries kept so users not subscribing those sets still get direct.
conflicts=[]
for other in list(IND)+['AI-Global']:
    exact=sorted(china & files[other])
    o_suf={d for t,d in files[other] if t=='DOMAIN-SUFFIX'}
    subset=sorted((t,d) for t,d in china if (t,d) not in files[other] and under(d,o_suf) and d not in o_suf)
    parent=sorted(d for t,d in china if t=='DOMAIN-SUFFIX' and any(x.endswith('.'+d) for _,x in files[other]))
    if exact or subset or parent:
        conflicts.append({'set':other,'exact':[f'{t},{d}' for t,d in exact],'china_subset_of_set':[f'{t},{d}' for t,d in subset],'china_parent_suffix':parent,'handling':'kept in China; ordering puts '+other+' before China so proxy wins when subscribed'})
# Proxy slim: Loyalsoldier gfw.txt skeleton (whitelist anti-misdirect shield;
# FINAL=proxy covers the rest). ProxyFull above stays full proxy.txt skeleton
# for blacklist-mode users (FINAL=direct).
gfw_base=parse_classical(os.path.join(SRC,'gfw.txt'))  # keyword etc dropped in parse
cover=set()
for f in list(IND)+['AI-Global']:
    cover|={d for t,d in files[f] if t=='DOMAIN-SUFFIX'}
cover_exact=set()
for f in list(IND)+['AI-Global']: cover_exact|=files[f]
proxy=set(); order_critical=[]
ind_domains=[d for f in IND for t,d in files[f]]
for t,d in gfw_base:
    if t in ('DOMAIN','DOMAIN-SUFFIX') and ('.' not in d or d in INFRA or under(d,apple_suffixes)):
        stats['proxy_excluded_apple_infra']+=1; continue
    if (t,d) in cover_exact: stats['proxy_removed_exact']+=1; continue
    if (t,d) in china: stats['proxy_removed_china_exact']+=1; continue
    if t in ('DOMAIN','DOMAIN-SUFFIX') and under(d,cover) and d not in cover:
        stats['proxy_removed_subset']+=1; continue
    if t=='DOMAIN-SUFFIX' and any(x.endswith('.'+d) for x in ind_domains):
        order_critical.append(d)
    proxy.add((t,d))
files['Proxy']=proxy; sources['Proxy']='Loyalsoldier surge-rules gfw.txt (GPL-3.0) slim skeleton minus independent/AI-Global subsets, excl. Apple/infra; parent suffixes retained (order-critical)'
TMPOUT=os.path.join(WORK,'out'); os.makedirs(TMPOUT)
# write
files['GeoIP-CN']={('GEOIP','CN')}; sources['GeoIP-CN']='manual single rule; resolved by client geoip-url database'
order=['Lan','Apple','AI-CN','AI-Global','YouTube','Google','GitHub','Microsoft','Telegram','Meta','X','Netflix','Spotify','Discord','Steam','PayPal','Amazon','Cloudflare','TikTok','Reddit','Wikipedia','Proxy','ProxyFull','China','ChinaIPs','ChinaIPs-IPv4','GeoIP-CN']
assert len(order)==27, len(order)
def fmt(t,d):
    return f"{t},{d},no-resolve" if t.startswith('IP-CIDR') else f"{t},{d}"
counts={}
for name in order:
    rules=sorted(files[name],key=lambda x:(x[0],x[1])); counts[name]=len(rules)
    body=[fmt(t,d) for t,d in rules]
    # M1: unchanged rule body keeps the old GENERATED timestamp, so a
    # no-change weekly run produces no diff (and heartbeat stays reachable)
    gen=NOW; old_path=os.path.join(OUT,name+'.list')
    if os.path.exists(old_path):
        old_lines=[l.rstrip('\n') for l in open(old_path)]
        old_body=[l for l in old_lines if l.strip() and not l.startswith('#')]
        old_gen=[l[len('# GENERATED: '):] for l in old_lines if l.startswith('# GENERATED: ')]
        if old_body==body and old_gen: gen=old_gen[0]
    lic='GPL-3.0' if 'GPL' in sources[name] else 'MIT'
    with open(os.path.join(TMPOUT,name+'.list'),'w') as fh:
        fh.write(f"# {name}.list - loon_plugins Loon rules\n# SOURCE: {sources[name]}\n# LICENSE: {lic}\n# COUNT: {len(rules)}\n# GENERATED: {gen}\n")
        if name=='Proxy': fh.write(f"# ORDER-CRITICAL parent suffixes retained: {len(order_critical)} (independent sets must precede Proxy)\n# USAGE: slim shield for whitelist mode (FINAL=proxy); do not subscribe together with ProxyFull\n")
        if name=='GeoIP-CN': fh.write('# USAGE: subscribe DIRECT, place last before FINAL (after ChinaIPs/ChinaIPs-IPv4) so domain sets decide first and GEOIP only catches unmatched domestic IPs\n')
        if name=='ProxyFull': fh.write("# USAGE: full list for blacklist mode (FINAL=direct); do not subscribe together with Proxy\n")
        for l in body: fh.write(l+'\n')
# M2: upstream provenance on disk (Actions logs expire). Deterministic
# content (no timestamp) so it only changes when upstream/counts change.
version={'upstream_sha':SHA,'counts':counts}
# preserve Privacy-Guard segment (owned by generate_privacy.py)
_old_ver_path=os.path.join(OUT,'VERSION.json')
if os.path.exists(_old_ver_path):
    try:
        _pg=json.load(open(_old_ver_path)).get('privacy_guard')
        if _pg: version['privacy_guard']=_pg
    except Exception: pass
version_text=json.dumps(version,ensure_ascii=False,indent=1,sort_keys=True)+'\n'
old_version=os.path.join(OUT,'VERSION.json')
if os.path.exists(old_version) and open(old_version).read()==version_text:
    shutil.copyfile(old_version,os.path.join(TMPOUT,'VERSION.json'))
else:
    open(os.path.join(TMPOUT,'VERSION.json'),'w').write(version_text)
# validation
pat=re.compile(r'^(DOMAIN|DOMAIN-SUFFIX),[a-z0-9._\-]+$|^(IP-CIDR|IP-CIDR6),[0-9a-fA-F:./]+,no-resolve$|^GEOIP,[A-Z]{2}$')
invalid=[]
for name in order:
    lines=[l.strip() for l in open(os.path.join(TMPOUT,name+'.list')) if l.strip() and not l.startswith('#')]
    assert len(lines)==len(set(lines)), name
    invalid+=[(name,l) for l in lines if not pat.match(l)]

# guardrails: count drift vs existing, sentinel checks; fail keeps previous
seq=['Lan','Apple','AI-CN','AI-Global','YouTube','Google','GitHub','Microsoft','Telegram','Meta','X','Netflix','Spotify','Discord','Steam','PayPal','Amazon','Cloudflare','TikTok','Reddit','Wikipedia','Proxy','China']
seq_pf=[('ProxyFull' if n=='Proxy' else n) for n in seq]
def match(domain,sequence=seq):
    for name in sequence:
        for t,d in files[name]:
            if t=='DOMAIN' and domain==d: return name
            if t=='DOMAIN-SUFFIX' and (domain==d or domain.endswith('.'+d)): return name
    return 'FINAL/GEOIP'
expected={'www.baidu.com':'China','www.google.com':'Google','www.youtube.com':'YouTube','chatgpt.com':'AI-Global','api.deepseek.com':'AI-CN','www.apple.com':'Apple','dl.google.com':'Google','fonts.googleapis.com':'Google','github.com':'GitHub','aka.ms':'Microsoft','x.com':'X','www.doubao.com':'AI-CN','claude.ai':'AI-Global','t.me':'Telegram','www.xigua.com':'China','www.idlefish.com':'China','oss-cn-beijing.aliyuncs.com':'China','c.mi.com':'China','taptap.io':'China'}
# L3: ProxyFull-mode sentinels (blacklist: FINAL=direct)
expected_pf={'www.baidu.com':'China','www.bbc.com':'ProxyFull','www.nytimes.com':'ProxyFull','www.apple.com':'Apple','dl.google.com':'Google','fonts.googleapis.com':'Google'}
errors=[]
if invalid: errors.append(f'invalid rules: {invalid[:5]}')
for dom,want in expected.items():
    got=match(dom)
    if got!=want: errors.append(f'sentinel {dom}: got {got}, want {want}')
for dom,want in expected_pf.items():
    got=match(dom,seq_pf)
    if got!=want: errors.append(f'sentinel(ProxyFull) {dom}: got {got}, want {want}')
# L3: ChinaIPs / ChinaIPs-IPv4 sentinels
import ipaddress
def ip_in(ip,rules):
    addr=ipaddress.ip_address(ip)
    return any(addr in ipaddress.ip_network(d) for t,d in rules if t.startswith('IP-CIDR'))
if not ip_in('223.5.5.5',files['ChinaIPs']): errors.append('sentinel ChinaIPs: 223.5.5.5 not covered')
if not ip_in('223.5.5.5',files['ChinaIPs-IPv4']): errors.append('sentinel ChinaIPs-IPv4: 223.5.5.5 not covered')
if any(t=='IP-CIDR6' for t,d in files['ChinaIPs-IPv4']): errors.append('ChinaIPs-IPv4 contains IP-CIDR6')
if not any(t=='IP-CIDR6' for t,d in files['ChinaIPs']): errors.append('ChinaIPs lost its IPv6 ranges')
if files['GeoIP-CN']!={('GEOIP','CN')}: errors.append('sentinel GeoIP-CN: must be exactly GEOIP,CN')
for name in order:
    old_path=os.path.join(OUT,name+'.list')
    if os.path.exists(old_path):
        old=sum(1 for l in open(old_path) if l.strip() and not l.startswith('#'))
        if old and abs(counts[name]-old)>max(old*0.2,50):
            errors.append(f'count drift {name}: {old} -> {counts[name]}')
    if counts[name]==0: errors.append(f'empty {name}')
if errors:
    print('GUARDRAIL FAILED, keeping previous rules:',*errors,sep='\n',file=sys.stderr); sys.exit(1)
# atomic-ish publish: all files generated+validated in TMPOUT first,
# then swap whole rules dir so no new/old mix on failure above
# copy-through: rules/privacy-src/ is curation data for Privacy-Guard,
# not generated here; carry it into the new rules/ tree so the swap
# below does not delete it
_ps=os.path.join(OUT,'privacy-src')
if os.path.isdir(_ps):
    shutil.copytree(_ps,os.path.join(TMPOUT,'privacy-src'))
staging=OUT+'.staging'; old=OUT+'.old'
for p in (staging,old):
    if os.path.isdir(p): shutil.rmtree(p)
shutil.copytree(TMPOUT,staging)
if os.path.isdir(OUT): os.rename(OUT,old)
os.rename(staging,OUT)
if os.path.isdir(old): shutil.rmtree(old)
print(json.dumps({'counts':counts,'total':sum(counts.values()),'upstream_sha':SHA,'stats':dict(stats),'proxyfull_manual_parent_suffixes':sorted(pf_manual),'china_conflicts':conflicts},ensure_ascii=False,indent=1))

# --- sing-box / Hiddify output -------------------------------------------
# Same generated sets, second format: rules/singbox/<name>.json in sing-box
# rule-set JSON (version 3). Hiddify/sing-box clients subscribe these URLs
# directly; generated inside this script so the existing twice-weekly
# workflow (which commits rules/) publishes them with no workflow change.
# GEOIP,CN has no rule-set equivalent (needs a geoip database), so GeoIP-CN
# is skipped; ChinaIPs/ChinaIPs-IPv4 cover the IP layer instead.
def write_singbox():
    sb_dir=os.path.join(OUT,'singbox'); os.makedirs(sb_dir,exist_ok=True)
    sb_counts={}
    for name in order:
        if name=='GeoIP-CN': continue
        domain=[]; suffix=[]; cidr=[]
        for t,d in sorted(files[name]):
            if t=='DOMAIN': domain.append(d)
            elif t=='DOMAIN-SUFFIX': suffix.append(d)
            elif t.startswith('IP-CIDR'): cidr.append(d)
            else: raise ValueError(f'singbox: unconvertible {t},{d} in {name}')
        rule={}
        if domain: rule['domain']=domain
        if suffix: rule['domain_suffix']=suffix
        if cidr: rule['ip_cidr']=cidr
        doc={'version':3,'rules':[rule]}
        text=json.dumps(doc,ensure_ascii=False,indent=1)+'\n'
        path=os.path.join(sb_dir,name+'.json')
        # M1-style: unchanged content keeps old file (no diff churn)
        if not (os.path.exists(path) and open(path).read()==text):
            open(path,'w').write(text)
        sb_counts[name]=len(domain)+len(suffix)+len(cidr)
        assert sb_counts[name]==counts[name], (name,sb_counts[name],counts[name])
    return sb_counts
singbox_counts=write_singbox()
print(json.dumps({'singbox_counts':singbox_counts},ensure_ascii=False))

# --- Privacy-Guard plugin -------------------------------------------------
# Same twice-weekly run regenerates plugins/Privacy-Guard.lpx from its four
# upstreams. Fail-closed inside generate_privacy (previous plugin kept);
# a privacy failure must not block the rules publish above, so it is
# reported but not fatal here. NOTE: workflow commit step must include
# plugins/Privacy-Guard.lpx or the regenerated plugin will not be committed.
try:
    sys.path.insert(0, os.path.join(BASE, 'scripts'))
    import generate_privacy
    _rc = generate_privacy.main()
    if _rc != 0:
        print('Privacy-Guard generation failed; previous plugin kept', file=sys.stderr)
except Exception as _e:
    print(f'Privacy-Guard generation error, previous plugin kept: {_e}', file=sys.stderr)
