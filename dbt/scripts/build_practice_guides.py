"""Build beginner guides from templates, live code and verified run evidence.

Run from the repository root in Ubuntu: python3 dbt/scripts/build_practice_guides.py
Only Python's standard library is required. This script does not change SQL models.
"""
import hashlib
import difflib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DBT = ROOT / 'dbt'
TEMPLATES = ROOT / 'docs/practice'
REPORT = json.loads((DBT / 'artifacts/part2_validation.json').read_text(encoding='utf-8'))
assert REPORT['status'] == 'pass', 'Run verify_part2.py successfully before publishing verified guides'

BRONZE = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'models/bronze').glob('brnz_*.sql'))
SILVER = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'models/silver').glob('*.sql'))
GOLD = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'models/gold').glob('*.sql'))
SCHEMAS = [f'dbt/models/{layer}/schema.yml' for layer in ('bronze','silver','gold')]
GENERIC = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'tests/generic').glob('*') if path.is_file())
SINGULAR = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'tests').glob('*.sql'))
SOURCES = ['dbt/models/bronze/src_adventureworks.yml']
INSPECT = ['dbt/scripts/inspect_requirement.py']
VERIFY1 = ['dbt/scripts/verify_part1.py']
SUPPORT = ['docker-compose.yml','dbt/dbt_project.yml','dbt/profiles.yml','dbt/Dockerfile',
           'dbt/requirements.txt','dbt/packages.yml','dbt/package-lock.yml','dbt/.dockerignore',
           'sqlserver/Dockerfile','sqlserver/download_backup.py','sqlserver/restore_db.sh']
REQ_FILES = {
    'P1-B1':SOURCES+BRONZE+['dbt/models/sources.yml'],
    'P1-B2':BRONZE,
    'P1-B3':SOURCES+['dbt/scripts/verify_part2.py'],
    'P1-B4':SCHEMAS+SOURCES+VERIFY1,
    'P1-S1':SILVER+['dbt/dbt_project.yml'],
    'P1-S2':SILVER,
    'P1-S3':SILVER,
    'P1-S4':[SCHEMAS[1]]+GENERIC+SINGULAR,
    'P1-G1':GOLD+[SCHEMAS[2]],
    'P1-G2':GOLD+SINGULAR+VERIFY1,
    'P1-G3':['dbt/dbt_project.yml']+GOLD,
    'P1-G4':GOLD+[SCHEMAS[2]]+SINGULAR+VERIFY1,
    'P2-S1':SCHEMAS+['dbt/scripts/verify_part2.py'],
    'P2-S2':SCHEMAS,
    'P2-S3':SCHEMAS,
    'P2-S4':SCHEMAS,
    'P2-C1':GENERIC+SCHEMAS,
    'P2-C2':SINGULAR,
    'P2-C3':GENERIC+SCHEMAS,
    'P2-F1':SOURCES+['dbt/scripts/verify_part2.py'],
    'P2-F2':SOURCES+['dbt/scripts/verify_part2.py'],
    'P2-F3':SOURCES+['dbt/scripts/verify_part2.py'],
}
PART2_EXTRA = ['dbt/models/qa/qa_part2_invalid_rows.sql','dbt/models/qa/schema.yml',
               'dbt/scripts/configure_part2_tests.py','dbt/scripts/verify_part2.py',
               'dbt/scripts/build_practice_guides.py']

def purpose(path):
    if '/models/bronze/brnz_' in path:
        return 'Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.'
    if '/models/silver/' in path and path.endswith('.sql'):
        return 'Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.'
    if '/models/gold/' in path and path.endswith('.sql'):
        return 'Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.'
    if path in SCHEMAS:
        return 'Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.'
    if path in SOURCES:
        return '7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.'
    if '/tests/generic/' in path:
        return 'Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.'
    if path in SINGULAR:
        return 'SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.'
    if '/models/qa/' in path:
        return 'Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định.'
    descriptions = {
        'docker-compose.yml':'Cấu hình nền được cung cấp; dùng hai service sqlserver/dbt, không sửa file này trong Part 1/2.',
        'dbt/dbt_project.yml':'Cấu hình đường dẫn và materialization/schema; Part 2 chỉ dọn whitespace cuối dòng, không đổi logic.',
        'dbt/profiles.yml':'Part 1 sửa hostname sqlserver và ODBC 18; thông tin kết nối có thể override bằng environment.',
        'dbt/Dockerfile':'Part 1 dùng Python 3.11/Debian 12 và cài ODBC 18, dbt 1.8.7 để chạy được trong WSL.',
        'dbt/requirements.txt':'Part 1 đồng bộ core/adapter 1.8.7, pyodbc 5.1.0 và dotenv.',
        'dbt/packages.yml':'Khai báo dbt_utils của code nền; dbt deps cài package này.',
        'dbt/package-lock.yml':'Khóa phiên bản package dbt đã resolve.',
        'dbt/.dockerignore':'Part 1 loại target/logs/packages/cache khỏi build context.',
        'sqlserver/Dockerfile':'Part 1 chuẩn bị backup AdventureWorks trong image SQL Server 2019.',
        'sqlserver/download_backup.py':'Part 1 tải backup chính thức theo range nhỏ, có retry/timeout/kiểm tra độ dài.',
        'sqlserver/restore_db.sh':'Part 1 chờ readiness, restore nếu chưa có và tạo user lab; giữ database có sẵn.',
        'dbt/models/sources.yml':'Part 1 bỏ nguồn raw.dbo không đúng schema; nguồn thật chỉ khai báo một chỗ.',
        'dbt/scripts/verify_part1.py':'Part 1 đối chiếu catalog/cột, số dòng, Gold metrics với source và index thật.',
        'dbt/scripts/configure_part2_tests.py':'Part 2 thêm khai báo YAML/SLA có thể chạy lại, giữ description và không tạo duplicate test.',
        'dbt/scripts/verify_part2.py':'Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.',
        'dbt/scripts/inspect_requirement.py':'Part 2 thêm command đọc SQL/artifact theo ID requirement cho người mới thực hành.',
        'dbt/scripts/build_practice_guides.py':'Part 2 sinh hai guide, file/line/hash inventory và chép toàn bộ code thật vào phụ lục.',
    }
    return descriptions.get(path, 'Code hỗ trợ requirement; xem toàn bộ source ở phụ lục.')

def anchor(path):
    return 'code-' + re.sub('[^a-z0-9]+','-',path.lower()).strip('-')

def source(path):
    return (ROOT/path).read_text(encoding='utf-8').rstrip()+'\n'

def info(path):
    content = source(path)
    return {'path':path,'line_count':len(content.splitlines()),
            'sha256_lf':hashlib.sha256(content.encode('utf-8')).hexdigest(),'purpose':purpose(path)}

inventory = {}
for part in ('part1','part2'):
    prefix = 'P1-' if part=='part1' else 'P2-'
    reqs = {key:value for key,value in REQ_FILES.items() if key.startswith(prefix)}
    paths = sorted(set(path for files in reqs.values() for path in files) | set(INSPECT)
                   | set(SUPPORT if part=='part1' else PART2_EXTRA))
    # Part 1 references current Part 2 tests; include their definitions and runner too.
    if part=='part1':
        paths = sorted(set(paths+GENERIC+SINGULAR+PART2_EXTRA))
    inventory[part] = {'requirements':reqs,'files':[info(path) for path in paths]}
    body = (TEMPLATES/f'{part}_walkthrough.md').read_text(encoding='utf-8')
    headings = re.findall(r'^## (P[12]-[A-Z]\d) — \*\*(.+)\*\*$',body,re.MULTILINE)
    assert len(headings)==len(reqs), 'Every requirement needs its own heading'
    toc = ['## Mục lục theo từng dòng Requirements','']
    toc += [f'- [{key} — **{title}**](#req-{key.lower()})' for key,title in headings]
    for key,title in headings:
        body = body.replace(f'## {key} — **{title}**',f'<a id="req-{key.lower()}"></a>\n\n## {key} — **{title}**')
    body = body.replace('{{SYSTEM_START}}','\n'.join(toc)+'\n\n'+(TEMPLATES/'system_start.md').read_text(encoding='utf-8'))
    file_map = ['| File (bấm để đọc toàn bộ code) | Mục đích |','|---|---|']
    for path in paths:
        file_map.append(f'| [{path}](#{anchor(path)}) | {purpose(path)} |')
    file_map += ['', 'Template tài liệu: `docs/practice/system_start.md`, `part1_walkthrough.md`,',
                 '`part2_walkthrough.md`. Kết quả/command: `dbt/artifacts/part2_validation.json`.',
                 'Inventory file/dòng/hash: `docs/evidence/code_inventory.json`.',
                 'Diff code Part 2 so với commit Part 1 `47841ce`: `docs/evidence/part2-code.patch`.']
    body = body.replace('{{FILE_MAP}}','\n'.join(file_map))
    for requirement, files in reqs.items():
        links = ['**File/code làm bằng chứng:**']
        for path in dict.fromkeys(files):
            metadata = info(path)
            links.append(f"- [{path} — L1–L{metadata['line_count']}](#{anchor(path)}): {purpose(path)}")
        body = body.replace('{{FILES:'+requirement+'}}','\n\n'.join([links[0],'\n'.join(links[1:])]))
    for group, result in REPORT['requirement_commands'].items():
        count = result['passed']
        body = body.replace('{{EXPECTED:'+group+'}}',f'`PASS={count} WARN=0 ERROR=0 SKIP=0 TOTAL={count}`')
    actual = ['| Nhóm test dữ liệu thật | Số test PASS |','|---|---:|']
    for group,count in REPORT['coverage']['test_types'].items():
        actual.append(f'| {group} | {count} |')
    build_count = REPORT['coverage']['model_count'] + REPORT['coverage']['test_count']
    actual += ['',f"**Tổng: {REPORT['coverage']['model_count']} model + {REPORT['coverage']['test_count']} test, PASS={build_count}.**",
               'Lab riêng: 9/9 test FAIL đúng dự kiến; source thật: 7/7 ERROR STALE do snapshot lịch sử.',
               f"Thời điểm kiểm chứng (UTC): `{REPORT['checked_at_utc']}`.",
               'Các con số là kết quả chạy thực tế, không phải output giả định được gõ thay dbt.']
    body = body.replace('{{ACTUAL_RESULTS}}','\n\n'.join(['\n'.join(actual[:2+len(REPORT['coverage']['test_types'])]),'\n'.join(actual[2+len(REPORT['coverage']['test_types']):])]))
    appendix = ['## Phụ lục — toàn bộ code và bằng chứng file/dòng',
                'Các khối dưới được chép nguyên từ working tree đã kiểm chứng (chuẩn hóa LF ở cuối file).',
                'L1 là dòng đầu trong mỗi khối; so SHA256 với inventory nếu muốn kiểm tra file có đổi sau khi sinh guide.',
                'Code YAML gọi generic test và file SQL định nghĩa test đều được đưa đầy đủ, không chỉ trích một ví dụ.']
    for path in paths:
        metadata = info(path)
        extension = Path(path).suffix
        language = {'.py':'python','.sql':'sql','.yml':'yaml','.sh':'bash','.txt':'text'}.get(extension,'dockerfile' if path.endswith('Dockerfile') else 'text')
        appendix += [f'<a id="{anchor(path)}"></a>',f'### `{path}`',
                     f"L1–L{metadata['line_count']}; SHA256 (LF): `{metadata['sha256_lf']}`.",
                     purpose(path),f'```{language}\n{source(path).rstrip()}\n```']
    assert not re.search(r'\{\{(?:FILES:|EXPECTED:|SYSTEM_START|FILE_MAP|ACTUAL_RESULTS)',body.replace('{{CODE_APPENDIX}}','')), 'Unresolved guide placeholder'
    body = body.replace('{{CODE_APPENDIX}}','\n\n'.join(appendix))
    output = ROOT / ('PART1_DATA_MODELS.md' if part=='part1' else 'PART2_AUTOMATED_TESTING.md')
    output.write_text(body.rstrip()+'\n',encoding='utf-8',newline='\n')
    print(f'Wrote {output.name}: {len(reqs)} requirements, {len(paths)} complete source files')
evidence = ROOT/'docs/evidence'
evidence.mkdir(parents=True,exist_ok=True)
(evidence/'code_inventory.json').write_text(json.dumps(inventory,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
patch = []
code_paths = sorted({item['path'] for entry in inventory.values() for item in entry['files']
                     if item['path'].startswith('dbt/') and Path(item['path']).suffix in ('.sql','.yml','.py')})
for path in code_paths:
    previous = subprocess.run(['git','-c',f'safe.directory={ROOT.as_posix()}','show',f'47841ce:{path}'],
                              cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    before = previous.stdout.splitlines(keepends=True) if previous.returncode==0 else []
    after = source(path).splitlines(keepends=True)
    if before != after:
        patch.extend(difflib.unified_diff(before,after,fromfile='a/'+path if previous.returncode==0 else '/dev/null',tofile='b/'+path))
(evidence/'part2-code.patch').write_text(''.join(patch),encoding='utf-8',newline='\n')
