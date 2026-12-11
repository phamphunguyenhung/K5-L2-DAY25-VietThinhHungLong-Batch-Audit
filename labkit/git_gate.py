"""Git evidence for the two Day 25 submission milestones."""

import re
import subprocess


LOCK_TAG = "lock-d25"
FINAL_TAG = "submit-d25"
FINAL_ADDITIONS = re.compile(
    r"ket-qua/(?:present\.pdf|verdict_revised\.json)|report/team/(?:group_report|[0-9][0-9A-Za-z]*_[^\s/]+)\.md"
)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", errors="replace")


def tag_commit(repo, name):
    result = git(repo, "rev-parse", "--verify", f"refs/tags/{name}^{{commit}}")
    if result.returncode:
        raise ValueError(f"thiếu tag {name}")
    return result.stdout.strip()


def check_after_lock(repo, final_ref, *, staged=False):
    lock = tag_commit(repo, LOCK_TAG)
    if not staged and git(repo, "merge-base", "--is-ancestor", lock, final_ref).returncode:
        raise ValueError(f"{LOCK_TAG} phải là tổ tiên của commit nộp cuối")
    result = git(repo, "diff", "--no-renames", "--name-only", "-z", lock, final_ref)
    if result.returncode:
        raise ValueError("không so được commit nộp cuối với tag khóa")
    changed = [name for name in result.stdout.split("\0") if name and not FINAL_ADDITIONS.fullmatch(name)]
    if changed:
        raise ValueError("tệp đã khóa bị đổi: " + ", ".join(changed))

MEMBER_REPORT = re.compile(r"report/team/([0-9][0-9A-Za-z]*)_[^\s/]+\.md")


def team_members(repo):
    """Read MSSVs from the roster table in TEAM.md."""
    lines = (repo / "TEAM.md").read_text(encoding="utf-8-sig").splitlines()
    heading = next((i for i, line in enumerate(lines) if line.strip() == "## Thành viên"), None)
    rows = []
    if heading is not None:
        for line in lines[heading + 1:]:
            line = line.strip()
            if line.startswith("#"):
                break
            if not line.startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if cells[0] == "MSSV" or re.fullmatch(r":?-+:?", cells[0]):
                continue
            if not any(cells):
                continue
            if len(cells) != 4 or not re.fullmatch(r"[0-9][0-9A-Za-z]*", cells[0]) or not all(cells):
                raise ValueError("TEAM.md: điền MSSV, họ và tên, mã vai và phần việc cho mỗi thành viên")
            rows.append(cells[0])
    if not rows:
        raise ValueError("TEAM.md: thiếu danh sách MSSV trong bảng Thành viên")
    if len(rows) != len(set(rows)):
        raise ValueError("TEAM.md: bảng Thành viên có MSSV trùng")
    return set(rows)


def check_member_reports(repo, tracked):
    """Require one nonempty committed report for each MSSV in the locked roster."""
    from collections import Counter

    members = team_members(repo)
    reports = Counter(match[1] for name in tracked if (match := MEMBER_REPORT.fullmatch(name))
                      and (repo / name).is_file() and (repo / name).stat().st_size > 0)
    missing = sorted(members - reports.keys())
    if missing:
        raise ValueError("thiếu báo cáo cá nhân cho MSSV: " + ", ".join(missing))
    unexpected = sorted(reports.keys() - members)
    if unexpected:
        raise ValueError("báo cáo cá nhân có MSSV ngoài TEAM.md: " + ", ".join(unexpected))
    duplicates = sorted(mssv for mssv, n in reports.items() if n > 1)
    if duplicates:
        raise ValueError("có nhiều báo cáo cá nhân cho MSSV: " + ", ".join(duplicates))
