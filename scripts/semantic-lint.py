#!/usr/bin/env python3
from __future__ import annotations
import json, re, sys, tomllib
from pathlib import Path
from codex_compatibility import load_registry, canonical_digest
from documentation import audit as audit_documentation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
from cp_runtime.capability_registry import load_registry as load_capability_registry
errors=[]
manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
if manifest.get('version')!='8.0.2': errors.append('manifest 版本不是 8.0.2')
if manifest.get('user_skills_target')!='$HOME/.agents/skills': errors.append('账户 Skill 目标不是 $HOME/.agents/skills')
plugin=json.loads((ROOT/'.codex-plugin'/'plugin.json').read_text(encoding='utf-8'))
if plugin.get('version')!='8.0.2': errors.append('Plugin 版本不一致')
if manifest.get('default_locale')!='zh-CN' or manifest.get('supported_locales')!=['zh-CN','en']:
    errors.append('双语发行声明无效')
for previous in ('6.1.0','6.2.0','6.3.0','6.4.0','6.5.0','6.6.0','7.0.0','7.1.0','7.2.0','7.3.0','7.4.0','7.4.1','7.4.2','7.4.3','7.4.4','7.4.5','7.4.6','7.5.0','7.5.1','7.6.0','7.6.1','7.6.2','7.7.0','7.7.1','7.9.2','7.10.0','7.13.0','7.14.5','7.14.6','7.15.2','7.16.0','7.16.1','7.16.2','7.17.0','7.17.3','7.18.0','7.18.1','8.0.0','8.0.1'):
    if previous not in manifest.get('upgrade_from',[]): errors.append('缺少 %s -> V8.0.2 升级声明' % previous)
registry=load_registry(ROOT/'config'/'codex-compatibility-v1.json','8.0.2')
for verifier in ("release-attestation.py", "verify-release.py"):
    source = (ROOT / "scripts" / verifier).read_text(encoding="utf-8")
    pin = re.search(r'^COMPATIBILITY_REGISTRY_DIGEST = "([a-f0-9]{64})"$', source, re.MULTILINE)
    if not pin or pin[1] != canonical_digest(registry):
        errors.append("Release registry pin mismatch in " + verifier)
registered=[item['version'] for item in registry['versions']]
if manifest.get('codex_compatibility',{}).get('verified_versions')!=registered:
    errors.append('Manifest Codex 兼容窗口与注册表不一致')
capability_registry=load_capability_registry(ROOT/'config'/'capability-registry-v1.json')
if len(capability_registry.get('entries',[]))!=25:
    errors.append('AUTO 能力注册表不是 C01-C25 完整映射')
if manifest.get('authority_registry',{}).get('capability_registry')!='config/capability-registry-v1.json':
    errors.append('Manifest 缺少 capability-registry/1 权威指针')
acceptance=json.loads((ROOT/'config'/'r3-acceptance-v1.json').read_text(encoding='utf-8'))
expected={'U':12,'UX':40,'M':12,'T':4}
if acceptance.get('schema_version')!='r3-acceptance/1' or any(len(acceptance.get('groups',{}).get(key,[]))!=count for key,count in expected.items()):
    errors.append('R3 U/UX/M/T 验收映射不完整')
hooks=json.loads((ROOT/'hooks'/'enhancement-hooks.json').read_text(encoding='utf-8')).get('hooks',{})
required={'UserPromptSubmit','PreToolUse','PostToolUse','SubagentStart','SubagentStop','Stop','SessionEnd'}
if not required.issubset(hooks): errors.append('生命周期 Hooks 不完整')
required.add('Interrupt')
if not required.issubset(hooks): errors.append('Interrupt Hook is missing')
if not (ROOT/'hooks'/'cp_hook.cmd').is_file(): errors.append('缺少 Windows Hook 启动器')
if not (ROOT/'hooks'/'cp_gate.cmd').is_file(): errors.append('缺少 Windows 文件门禁启动器')
skills=[x['name'] for x in manifest.get('skills',[])]
if len(skills)!=10 or len(set(skills))!=10: errors.append('V7 应包含 10 个唯一 Skill')
primary={'backend-engineering','frontend-engineering','ai-engineering','data-middleware-infrastructure'}
if not primary.issubset(skills): errors.append('V7 四主领域 Skill 不完整')
legacy={'java-backend-engineering','python-backend-ai-engineering','data-middleware-ai-infrastructure'}
if legacy.intersection(skills): errors.append('V7 Manifest 仍包含旧领域 Skill')
for name in skills:
    p=ROOT/'skills'/name/'SKILL.md'
    if not p.is_file(): errors.append('缺少 Skill: '+name)
    elif '---' not in p.read_text(encoding='utf-8')[:20]: errors.append('Skill frontmatter 缺失: '+name)
    english=ROOT/'locales'/'en'/'skills'/name/'SKILL.md'
    if not english.is_file() or '---' not in english.read_text(encoding='utf-8')[:20]:
        errors.append('英文 Skill 入口缺失: '+name)
for name in legacy:
    if (ROOT/'skills'/name).exists() or (ROOT/'locales'/'en'/'skills'/name).exists():
        errors.append('源码残留旧 Skill: '+name)
if not (ROOT/'skills'/'controlled-evolution-governance'/'SKILL.md').is_file(): errors.append('缺少受控演进治理 Skill')
global_text=(ROOT/'global'/'AGENTS.md').read_text(encoding='utf-8')
for phrase in ('project_id + repo_fingerprint','execution_authorization=NONE',
               'desktop-catalog-v3','Sol/medium','TaskOutcomeEvent V3'):
    if phrase not in global_text: errors.append('全局规则缺少: '+phrase)
manager=(ROOT/'scripts'/'package_manager.py').read_text(encoding='utf-8')
for phrase in ('user_skills_home','plugin_marketplace_root','reject_link_ancestors','--scope','standalone','recover','transaction'):
    if phrase not in manager: errors.append('安装器缺少: '+phrase)
for release_script in ('build-release.py','lifecycle-acceptance.py','dispatch-policy-acceptance.py','privacy-boundary-lint.py','seal-worker.py','event-archive.py','release-attestation.py','verify-release.py','payload-integrity.py','validate-v74.py','delegation-budget.py','delegation-calibration.py'):
    if not (ROOT/'scripts'/release_script).is_file(): errors.append('缺少 V7.4 发布证明脚本: '+release_script)
payload=json.loads((ROOT/'PLUGIN_PAYLOAD_MANIFEST.json').read_text(encoding='utf-8'))
if payload.get('version')!='8.0.2' or payload.get('file_count',0)<1: errors.append('Plugin payload manifest 无效')
english_reviewers=ROOT/'locales'/'en'/'custom-agents'
for reviewer in manifest.get('custom_agents',[]):
    candidate=english_reviewers/Path(reviewer['file']).name
    if not candidate.is_file():
        errors.append('英文 Reviewer 缺失: '+reviewer['name']); continue
    value=tomllib.loads(candidate.read_text(encoding='utf-8'))
    if 'model' in value or 'model_reasoning_effort' in value:
        errors.append('英文 Reviewer 写死模型: '+reviewer['name'])
for primary in ('README.md','CHANGELOG.md','global/AGENTS.md','docs/USER_GUIDE_V7.6.md',
                'docs/INSTALLATION_RECOVERY.md','docs/CODEX_CONFIG_GUIDE.md',
                ):
    if not (ROOT/'locales'/'en'/primary).is_file(): errors.append('英文主界面缺失: '+primary)
for primary in ('docs/releases/v8.0.2/RELEASE_NOTES',
                'docs/releases/v8.0.2/VALIDATION_REPORT',
                'docs/releases/v8.0.2/AUDIT_REPORT'):
    if not (ROOT/(primary + '.en.md')).is_file(): errors.append('英文发行记录缺失: %s' % primary)
text_extensions={'.md','.json','.toml','.yaml','.py','.ps1','.sh','.cmd'}
banned_natural_language={
    '\u4f60',
    '\u6211\u4eec',
    'Jim'+'my',
    '\u8c01\u8c01\u8c01',
    'C:\\'+'Users\\HP',
}
excluded_brand='clau'+'de'
neutral_language_exclusions={Path('locales/en/runtime-strings.json')}
# 中文：固定的公开路由样例可包含口语人称；身份、路径与品牌检查不豁免。
# English: Fixed public routing prompts may use conversational pronouns; identity, path and brand checks still apply.
spoken_fixture_paths={Path('tests/skill-routing-study-cases.json')}
url_pattern=re.compile(r'https?://[^\s\)\]\}>"\']+',re.IGNORECASE)
for path in ROOT.rglob('*'):
    if not path.is_file() or path.suffix not in text_extensions:
        continue
    relative=path.relative_to(ROOT)
    if relative.parts and relative.parts[0] in {'project-context','.git','sessions'}:
        continue
    text=path.read_text(encoding='utf-8')
    if excluded_brand in path.as_posix().lower() or excluded_brand in text.lower():
        errors.append('Codex 发行命中无关品牌: '+str(path.relative_to(ROOT)))
    if relative not in neutral_language_exclusions:
        neutral_text=url_pattern.sub('',text)
        fixture_data=json.loads(text) if relative in spoken_fixture_paths else {}
        spoken_fixture=(isinstance(fixture_data,dict) and fixture_data.get('schema')=='routing-study-cases/1'
                        and fixture_data.get('data_classification')=='public-synthetic')
        for phrase in banned_natural_language:
            if spoken_fixture and phrase in {chr(0x4f60),chr(0x6211)+chr(0x4eec)}:
                continue
            if phrase in neutral_text:
                errors.append('中性语言门禁命中 %s: %s' % (phrase.encode('unicode_escape').decode('ascii'),relative))
from cp_runtime import g6_catalog
reader = manifest["desktop_catalog_reader"]
current = g6_catalog.for_digest(g6_catalog.digest_for(reader["default_policy"]))
if (current.policy_id != g6_catalog.CURRENT_ID or current.algorithm != reader["algorithm"] or
        set(reader["supported_algorithms"]) != g6_catalog.ALGORITHMS):
    errors.append("Default routing policy does not match the reader registry")
for entry in g6_catalog.entries():
    g6_catalog.digest_for(entry["policy_id"])
ordinary = current.profiles[current.defaults["unknown"]]
if current.defaults["ordinary"] != ordinary["profile_id"]:
    errors.append("Unverified and ordinary task defaults differ")
for locale in (ROOT, ROOT / "locales/en"):
    for file in ("global/AGENTS.md", "docs/MODEL_ROUTING_AND_COST_POLICY.md",
                 "docs/SUBAGENT_INDEPENDENT_CONTEXT.md", "skills/multi-agent-independent-review/references/script-first-routing.md"):
        page = (locale / file).read_text(encoding="utf-8")
        label = ordinary["model"].replace("gpt-", "GPT-").replace("-sol", " Sol") + "/" + ordinary["effort"]
        if (current.policy_id not in page or label not in page or
                any(phrase in page for phrase in ("never use Sol", "terra-medium -> terra-high", "\u4e0d\u5f97\u4f7f\u7528 Sol"))):
            errors.append("Active routing description conflicts with catalog: " + file)
    for role in manifest["custom_agents"]:
        cfg = tomllib.loads((locale / role["file"]).read_text(encoding="utf-8"))
        if {"model", "model_reasoning_effort"} & cfg.keys():
            errors.append("Reviewer overrides the bound profile: " + role["name"])
documentation = audit_documentation(ROOT)
errors.extend('Documentation drift: ' + str(item) for item in documentation['findings'])
if errors:
    for e in errors: print('[FAIL]',e)
    raise SystemExit(1)
print('[OK] V8.0.2 语义校验通过：Desktop 范围、AUTO 注册、onboarding/1、Operation v2 与历史解释器边界一致')
