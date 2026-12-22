#!/bin/bash
# git_commit_safe.sh — 跨端 git 提交串行化门禁（根治 index.lock 争用·落实愿景①不靠人记得）
#
# 由 ~/bin/git wrapper 全自动拦截所有 `git commit`（零人工采纳·无尾巴）。
# 机制（机械·不靠人记得）：
#   1. fcntl.flock 同机跨进程串行化（macOS 兼容；所有端同机→真串行，进程崩溃自动释放锁·无死锁残留）。
#   2. partial commit 纪律：仅 git add 指定文件，杜绝 git add -A / 裸 git commit 吞掉他端 WIP；
#      暂存前的 reset 同样限定在本次 pathspec（2026-12-20 根治：原全量 `reset -q` 会把别窗已 add
#      未提交的条目静默 unstage，实证见下方循环内注释）。
#   3. 指数退避兜底：flock 等待超时或极端的 .git/index.lock 残留时，退避后仅当 lsof 确认无持有者
#      **且锁龄≥GCS_STALE_LOCK_MIN_AGE（默认 10s）**才清死锁再试（暂存与提交两阶段都兜底·最多 8 次；
#      龄闸是为堵 git close→rename 的毫秒级"无持有者但合法"空窗，⛔拿删锁当快路径）。
#   4. git core.quotepath=false：中文路径原始输出，根治含中文路径误报。
#   5. 锁 per-repo：lock 落在 `git rev-parse --show-toplevel` 下，正确泛化到所有仓库（不只 个人AI档案）。
# 用法（与 git 一致）：git_commit_safe.sh -m "提交信息" -- 文件1 文件2 ...
#       或 legacy：git_commit_safe.sh "提交信息" 文件1 文件2
# 禁止：-a/--all/--amend（partial commit 纪律：必须显式指定文件）
set -uo pipefail

# 真实 git（绕过 ~/bin/git wrapper，避免递归）
REAL_GIT="${GCS_GIT:-$(PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin command -v git)}"
[ -z "$REAL_GIT" ] && { echo "error: 找不到真实 git"; exit 1; }
export GCS_GIT="$REAL_GIT"

# 当前仓库根（per-repo 锁·正确泛化到所有仓库）
ROOT="$("$REAL_GIT" rev-parse --show-toplevel 2>/dev/null)" || { echo "error: 不在 git 仓库内"; exit 1; }
export GCS_LOCK="$ROOT/.git-commit.lock"

# 解析参数：支持 `git commit -m MSG [--] files` 与 `git commit MSG files`（legacy）
# 禁止 -a/--all/--amend（partial commit 纪律）
# -f/--force（2026-10-11）：透传给 add——修"新建档+被ignore"死洞（引擎搬迁顶层 logs 4件
#   被 .gitignore **/知识联邦引擎/logs/ 拦·add 静默不加→commit pathspec 未匹配已知文件·当日四犯）
MSG=""; declare -a FILES=(); FORCE=""
while [ $# -gt 0 ]; do
  case "$1" in
    -m|--message) MSG="$2"; shift 2 ;;
    -f|--force) FORCE="1"; shift ;;
    --amend|-a|--all|-A) echo "error: 禁止 -a/--amend（partial commit 纪律：必须显式指定文件）"; exit 1 ;;
    --) shift; while [ $# -gt 0 ]; do FILES+=("$1"); shift; done ;;
    --no-verify) shift ;;
    -*) echo "error: 不支持的 flag $1"; exit 1 ;;
    *)
      if [ -z "$MSG" ]; then MSG="$1"; else FILES+=("$1"); fi
      shift ;;
  esac
done
[ -z "$MSG" ] && { echo "error: 需要提交信息（-m MSG）"; exit 1; }
[ ${#FILES[@]} -eq 0 ] && { echo "error: 必须显式指定文件路径（partial commit 纪律）"; exit 1; }

export GCS_ADD_FORCE="$FORCE"
exec python3 - "$MSG" "${FILES[@]}" <<'PY'
import fcntl, os, sys, subprocess, time
repo_root = os.environ['GCS_LOCK'].rsplit('/.git-commit.lock', 1)[0]
lock_path = os.environ['GCS_LOCK']
git = os.environ.get('GCS_GIT', 'git')
msg = sys.argv[1]
files = sys.argv[2:]
# 死锁最小龄阈值（秒）——见 clear_stale_index_lock 内 2026-12-20 龄闸注释
try:
    _MIN_AGE = float(os.environ.get('GCS_STALE_LOCK_MIN_AGE', '10'))
except ValueError:
    _MIN_AGE = 10.0

def clear_stale_index_lock():
    # 仅当 lsof 确认无持有者才清死锁（铁律005：不动活进程锁）
    p = repo_root + '/.git/index.lock'
    if not os.path.exists(p):
        return
    holder = ''
    try:
        o = subprocess.run(['lsof', p], capture_output=True, text=True).stdout
        if len(o.splitlines()) > 1:
            holder = o.splitlines()[1].split()[1]
    except Exception:
        holder = ''
    if holder:
        print("  → lock 被进程 PID=%s 持有，等其释放" % holder)
        return
    # 🔴 2026-11-05 根治 TOCTOU 竞态（符合愿景·消除脆弱态·不靠人记得）：
    #   原 `os.remove(p)` 直接执行，与上方 exists/lsof 判定存在时间窗——
    #   窗内对方进程（如 auto-backup）释放锁→文件消失→os.remove 抛 FileNotFoundError
    #   使整个提交崩溃（实测 attempt2 即撞此窗）。根因＝"快照判定"与"删除动作"不同步，
    #   单补一行容错只是止血，未消除"基于过期快照主动删锁"的本质脆弱。
    #   根治＝① 删前即时 lsof 复核，收窄竞态窗、防误删活进程锁（数据毁坏方向）；
    #        ② os.remove 包 try/except OSError，吸收 ENOENT/权限等瞬时错误——
    #           锁已被对方释放=本就该无→吸收即正确；删失败交退避重试兜底，绝不崩。
    try:
        o2 = subprocess.run(['lsof', p], capture_output=True, text=True).stdout
        holder2 = o2.splitlines()[1].split()[1] if len(o2.splitlines()) > 1 else ''
    except Exception:
        holder2 = ''
    if holder2:
        print("  → 删除前复核发现 lock 被进程 PID=%s 持有（竞态窗内抢到），放弃删除等其释放" % holder2)
        return
    # 🔴 2026-12-20 补「close→rename 空窗」龄闸。lsof 只认**打开的 fd**，而 git 写索引是
    #    写 index.lock → close(fd) → rename 到 .git/index——close 与 rename 之间那几十毫秒里
    #    lock 文件"无持有者但完全合法"。此时删锁＝第二个写者得以自建 lock，两者先后 rename
    #    同一目标＝.git/index 可被截成 0 字节（本仓当日 15:05:01 症状的候选向量；⛔定案，
    #    写者身份未抓到，三条取证缺口落 未知未知/悬置区.md 残差#592）。
    #    判据＝只清"龄≥阈值"的锁：真死锁来自崩溃进程，龄必然远大于毫秒级窗口；不足龄即返回，
    #    交上层退避重试（1+2+4+…≈127s）自然等它消失。阈值 env GCS_STALE_LOCK_MIN_AGE 默认 10s。
    #    取不到 mtime（龄=-1）按"不够老"处理＝fail-closed，宁可不删也不误删活锁（铁律005）。
    try:
        _age = time.time() - os.path.getmtime(p)
    except OSError:
        _age = -1.0
    if _age < _MIN_AGE:
        print("  → 锁龄 %.2fs < 阈值 %.1fs（可能是 git close→rename 空窗而非死锁）·不清·交退避" % (_age, _MIN_AGE))
        return
    try:
        os.remove(p)
        print("  → 清掉无持有者死锁")
    except FileNotFoundError:
        # 锁已被对方进程释放＝本就该无，吸收即正确（TOCTOU 崩溃点根治）
        print("  → 锁已被对方释放（ENOENT·吸收·无需清·TOCTOU 根治生效）")
    except OSError as e:
        # 权限等其它瞬时错误：吸收，交退避重试兜底，绝不让提交崩
        print("  → 删锁遇瞬时错误（%s）·吸收·交退避重试" % e)

# 跨进程排他锁（macOS fcntl.flock·同机真串行·进程退出自动释放）
# 限时获取：60s 内拿不到（某端长时持有）即转退避兜底，绝不永久阻塞（落实愿景①不靠人记得·无脆弱态）
lf = open(lock_path, 'w')
_acquired = False
_deadline = time.time() + 60
while time.time() < _deadline:
    try:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        _acquired = True
        break
    except BlockingIOError:
        time.sleep(1)
if not _acquired:
    print("⚠️ flock 60s 内未取到 .git-commit.lock（可能有端长时持有），转入退避兜底…")

def g(*args):
    return subprocess.run([git, '-c', 'core.quotepath=false'] + list(args), capture_output=True, text=True)

MAX, BACKOFF = 8, 1
add_args = ['-f'] if os.environ.get('GCS_ADD_FORCE') else []
for i in range(1, MAX + 1):
    # 🔴 2026-12-20 根治「无 pathspec 全量 reset 吞他窗暂存」：原 `reset -q` 每次调用（含重试
    #    循环内最多 8 次）都把**整仓索引**回滚到 HEAD——别的窗口刚 `git add` 还未提交的内容被
    #    当场 unstage。实证＝沙箱 /tmp/gcs-ab.ZWdPPA：b.txt 已暂存 → 经本件提交 c.txt → 暂存集
    #    由 [b.txt] 变 []（内容还在盘上，但提交意图没了）。本仓当日后果＝record_identity.py／
    #    record_dialect_drift_guard.py／记录身份存量债务.md／记录方言豁免.md 四件"已 add 已入
    #    manifest"却从未进 HEAD（`git show HEAD:<路径>` rc=128 实测）。
    #    修法＝reset 只作用在本次 pathspec 上：既保住"提交前清掉本件陈旧暂存"的原意，又不碰别人。
    #    注：commit 本身已带 pathspec（下方 g('commit','-m',msg,'--',*files)），隔离性不靠这次全量 reset。
    s1 = g('reset', '-q', '--', *files)
    s2 = g('add', *(add_args + list(files)))
    if 'index.lock' in (s1.stderr + s2.stderr):
        print("attempt %d: 暂存阶段 index.lock 争用，退避 %ds…" % (i, BACKOFF))
        time.sleep(BACKOFF); BACKOFF *= 2
        clear_stale_index_lock()
        continue
    # 🔴 2026-10-15 批F add-rc 治理（§十七挂账闭）：add 非锁失败原被下方 no-op 判据吞成 rc=0——
    #   pathspec 不存在/权限错等真失败会以"无事可做幂等"面貌静默放行=假绿新形态。判据：非 lock 的 rc≠0 显形中止。
    if s2.returncode != 0:
        print("🔴 git add 失败(非锁·rc=%d)：%s\n  → 中止（⛔不把 add 失败吞成 no-op·台账§十七 add-rc 病名闭）" % (s2.returncode, s2.stderr.strip()[:220]))
        sys.exit(4)
    # 无事可做≠失败：文件无暂存差异（多半刚被同一路径提交过）时直接跳过——
    #   否则 ①调用方（systemlog watch 等）把"没什么可提交"记成「提交失败」假警报，
    #   ②且每次空转仍要付一遍 pre-commit 门禁链（实测 6.9s）。取证：本仓 watch 日志
    #   自 2026-09-02 起就是「checkpoint 成功 → 紧接着 3-5 次提交失败」的固定形态，
    #   根因就是这里把 no-op 当失败。判据：staged 集为空 ⇒ rc=0 幂等退出（内容确实在库）。
    staged = g('diff', '--cached', '--name-only', '--', *files).stdout.split()
    if not staged:
        print("no-op (attempt %d): 指定文件无暂存差异＝内容已在库，跳过 commit（rc=0·⛔把无事可做报成失败）" % i)
        sys.exit(0)
    r = g('commit', '-m', msg, '--', *files)
    # 🔴 2026-10-15 根治：本行原为 `commit --no-verify`——**凡经本包装器的提交一律跳过
    #    pre-commit 门禁链**（本仓 .git/hooks/pre-commit 11 道闸：README 漂移/技能版本真理源/
    #    SSOT 冻结段/版本真值守卫/表格形状/全角吞变量/SHADOW 三守卫/迁移扫查…），
    #    而钩子正文自己写着「⛔勿 --no-verify 绕过」——基础设施把自家门禁绕空了。
    #    ⚠️ 口径如实（本日两次测量更正过强结论）：门禁并非"全局没跑"——同仓另有不走包装器的
    #    提交路径（直连真 git）确实在跑：2026-10-15 留痕 pre_commit_chain 共 56 次／当日提交 71 次。
    #    真病＝**同一仓库的门禁强度取决于调用方 PATH 解析到哪个 git**＝不可预测的门禁；
    #    经包装器那一路＝0 道闸。修法＝去掉绕过动作，让两路一致有闸。
    #    实测取证（改前）：整链 rc=0·耗时 6.9s·12 个门禁件全在位 ⇒ 开钩子零新增红。
    #    串行化/退避/死锁清理全部保留（那才是本脚本存在的理由），只去掉绕过动作本身。
    if r.returncode == 0:
        head = subprocess.run([git, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
        print("commit OK (attempt %d): %s ｜ pre-commit 门禁链已执行（钩子非 0 时 git 根本不会提交）" % (i, head))
        sys.exit(0)
    blob = (r.stderr or '') + (r.stdout or '')
    if 'index.lock' in blob:
        print("attempt %d: index.lock 争用，退避 %ds 后重试…" % (i, BACKOFF))
        time.sleep(BACKOFF); BACKOFF *= 2
        clear_stale_index_lock()
        continue
    # ⛔ 只转 stderr：pre-commit 链的拦截理由多数打在 **stdout**，只打 stderr＝把拦截原因吞了
    #    （=新假绿源：端用户看到的是"commit 失败"，看不到"谁拦的、为什么拦"）
    if 'no changes added to commit' in blob or 'nothing to commit' in blob:
        print("no-op: 无暂存差异＝内容已在库（视同成功·⛔不当失败报警）")
        sys.exit(0)
    print("commit 被拒（非锁争用·非空提交）：优先怀疑 pre-commit 门禁拦截；原输出末 60 行如下：")
    for _l in (r.stdout or '').splitlines()[-60:]:
        print(_l)
    print(r.stderr)
    sys.exit(1)
print("commit 失败：超过 %d 次重试，请人工排查" % MAX); sys.exit(1)
PY
