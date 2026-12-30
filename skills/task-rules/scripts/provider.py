"""Merge request provider: one interface over GitHub (`gh api`), GitLab (`glab api`), and a manual fallback.

  provider.py detect [<dir>]     print PROVIDER (github | gitlab | manual), HOST, PROJECT, CLI, SIGNED_IN

Choice, first match wins: TASK_PROVIDER, the config's `providers` map {"<host>": "github" | "gitlab" | "manual"},
a host name containing github or gitlab, else manual. Every call goes through the provider's own CLI under the
user's existing sign-in: no token is read, stored, or printed here, and the remote URL itself is never printed
(it can carry credentials). Scripts import this module; a step the provider cannot do raises Manual, which the
scripts print as `MANUAL: <what to do by hand>` and exit 6.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.parse
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import (current_branch, die, git, git_ok, kv, load_config, posix, remote_name, run, usage, which,
                     WINDOWS)

MANUAL_EXIT = 6
DRAFT_TITLE = re.compile(r"^\s*(?:(?:\[draft\]|\(draft\)|draft:)\s*)+", re.I)
IMAGE = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}


class Manual(Exception):
    pass


def parse_remote(url):
    if not url or url.startswith(("/", "file:", ".")) or re.match(r"^[A-Za-z]:[\\/]", url):
        return "", ""
    m = re.match(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*://)?(?:[^@/]+@)?([^/:]+)(?::\d+)?[:/](.+?)(?:\.git)?/?$", url or "")
    if not m:
        return "", ""
    return m.group(1).lower(), m.group(2)


def stamp(s):
    if not s:
        return datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
    s = s.replace("Z", "+00:00")
    m = re.match(r"^(.*T\d\d:\d\d:\d\d)(\.\d+)?(.*)$", s)
    if m:
        frac = (m.group(2) or ".0")[1:7].ljust(6, "0")
        s = f"{m.group(1)}.{frac}{m.group(3) or '+00:00'}"
    try:
        return datetime.datetime.fromisoformat(s)
    except ValueError:
        return datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)


def json_stream(text):
    dec, i, vals = json.JSONDecoder(), 0, []
    text = text.strip()
    while i < len(text):
        v, j = dec.raw_decode(text, i)
        vals.append(v)
        i = j
        while i < len(text) and text[i].isspace():
            i += 1
    if len(vals) == 1:
        return vals[0]
    if vals and all(isinstance(v, list) for v in vals):
        return [x for v in vals for x in v]
    return vals


def scan_before_publish(files):
    text = [f for f in files if Path(f).suffix.lower() not in IMAGE]
    if text:
        r = run([sys.executable, str(Path(__file__).with_name("secrets_scan.py")), "files", *text], check=False)
        if r.returncode != 0:
            sys.stdout.write(r.stdout)
            die("secret scan failed: nothing was uploaded")
    if len(text) < len(files):
        print("CHECK: images are not scanned; look at each one for tokens, personal data, or customer data first")


class Provider:
    kind = "manual"
    cli = None

    def __init__(self, cwd, host, project):
        self.cwd, self.host, self.project = cwd, host, project

    def signed_in(self):
        return False

    def _manual(self, what):
        raise Manual(f"{what}: no {self.kind} adapter for {self.host or 'this remote'}; do it in the web UI")

    def find(self, branch):
        self._manual(f"find the open merge request for branch {branch}")

    def get(self, iid):
        self._manual(f"read merge request {iid}")

    def create(self, source, target, title, body, squash=False, remove_source=False, draft=False):
        self._manual(f"open a {'draft ' if draft else ''}merge request {source} -> {target} titled {title!r} with the description file's text")

    def undraft(self, iid):
        self._manual(f"mark merge request {iid} ready for review")

    def set_description(self, iid, body):
        self._manual(f"replace the description of merge request {iid}")

    def ci_jobs(self, sha):
        self._manual(f"read the CI status of {sha}")

    def ci_trace(self, job):
        self._manual(f"read the log of CI job {job}")

    def ci_retry(self, job):
        self._manual(f"retry CI job {job}")

    def notes(self, iid):
        self._manual(f"read the comments of merge request {iid}")

    def post_note(self, iid, body):
        self._manual(f"post a comment on merge request {iid}")

    def reply(self, iid, discussion, body):
        self._manual(f"reply in thread {discussion} of merge request {iid}")

    def resolve(self, iid, discussion):
        self._manual(f"resolve thread {discussion} of merge request {iid}")

    def approvals(self, iid):
        self._manual(f"read the approvals of merge request {iid}")

    def me(self):
        self._manual("read the signed-in user")

    def upload(self, files):
        return self.evidence_branch(files)

    def raw_link(self, commit, path):
        return ""

    def evidence_branch(self, files):
        scan_before_publish(files)
        rem = remote_name()
        branch = os.environ.get("TASK_EVIDENCE_BRANCH", "task-evidence")
        prefix = re.sub(r"[^A-Za-z0-9._-]+", "-", current_branch(self.cwd) or "detached").strip("-") or "detached"
        out = []
        for _ in range(3):
            git("-C", self.cwd, "fetch", "--quiet", rem, f"+refs/heads/{branch}:refs/task-evidence/{branch}",
                check=False)
            parent = git("-C", self.cwd, "rev-parse", "--verify", "--quiet", f"refs/task-evidence/{branch}",
                         check=False)
            fd, index = tempfile.mkstemp(prefix="task-evidence-index-")
            os.close(fd)
            os.unlink(index)
            env = dict(os.environ, GIT_INDEX_FILE=index)
            try:
                if parent:
                    run(["git", "-C", self.cwd, "read-tree", parent], env=env)
                out = []
                for f in files:
                    data = Path(f).read_bytes()
                    path = f"{prefix}/{hashlib.sha256(data).hexdigest()[:12]}-{Path(f).name}"
                    blob = run(["git", "-C", self.cwd, "hash-object", "-w", "--", os.path.abspath(f)],
                               env=env).stdout.strip()
                    run(["git", "-C", self.cwd, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"],
                        env=env)
                    out.append((f, path))
                tree = run(["git", "-C", self.cwd, "write-tree"], env=env).stdout.strip()
            finally:
                if os.path.exists(index):
                    os.unlink(index)
            args = ["git", "-C", self.cwd, "commit-tree", tree, "-m", f"evidence for {prefix}"]
            if parent:
                args[5:5] = ["-p", parent]
            commit = run(args).stdout.strip()
            if git_ok("-C", self.cwd, "push", "--quiet", rem, f"{commit}:refs/heads/{branch}"):
                break
        else:
            die(f"could not push the evidence branch {branch} after 3 tries")
        result = []
        for f, path in out:
            link = self.raw_link(commit, path)
            name = Path(f).name
            if not link:
                result.append((f, f"{branch}@{commit[:12]}:{path}"))
            elif Path(f).suffix.lower() in IMAGE:
                result.append((f, f"![{name}]({link})"))
            else:
                result.append((f, f"[{name}]({link})"))
        return result


class GitHub(Provider):
    kind = "github"
    cli = "gh"

    def _base(self):
        return ["gh", "api"] + ([] if self.host in ("github.com", "") else ["--hostname", self.host])

    def api(self, path, method="GET", body=None, paginate=False, raw=False):
        args = self._base() + ["-X", method, path]
        if paginate:
            args.append("--paginate")
        if body is not None:
            args += ["-H", "Content-Type: application/json", "--input", "-"]
        r = run(args, cwd=self.cwd, check=False, input=None if body is None else json.dumps(body))
        if r.returncode != 0:
            sys.stderr.write(r.stderr)
            die(f"gh api {method} {path} failed (exit {r.returncode})")
        if raw:
            return r.stdout
        return json_stream(r.stdout) if r.stdout.strip() else {}

    def gql(self, query, **variables):
        r = self.api("graphql", "POST", {"query": query, "variables": variables})
        if r.get("errors"):
            die("GraphQL: " + "; ".join(e.get("message", "?") for e in r["errors"]))
        return r["data"]

    def repo(self, rest=""):
        return f"repos/{self.project}{rest}"

    def signed_in(self):
        return run(["gh", "auth", "status", "--hostname", self.host or "github.com"], check=False).returncode == 0

    def raw_link(self, commit, path):
        return f"https://{self.host}/{self.project}/blob/{commit}/{urllib.parse.quote(path)}?raw=true"

    def _pr(self, p, checks=True):
        state = "merged" if p.get("merged_at") else ("closed" if p.get("state") == "closed" else "opened")
        mergeable = p.get("mergeable")
        head = (p.get("head") or {}).get("sha")
        pipeline, url = "none", ""
        if checks and head:
            jobs = self.ci_jobs(head)["jobs"]
            if jobs:
                st = {j["status"] for j in jobs if j["class"] == "required"}
                pipeline = ("failed" if st & {"failed", "canceled"} else
                            "running" if st - {"success", "skipped", "manual"} else "success")
            url = f"https://{self.host}/{self.project}/pull/{p.get('number')}/checks"
        return {"iid": p.get("number"), "url": p.get("html_url"), "author": (p.get("user") or {}).get("login"),
                "state": state, "draft": p.get("draft"), "source": (p.get("head") or {}).get("ref"),
                "target": (p.get("base") or {}).get("ref"), "head": head,
                "conflicts": None if mergeable is None else (not mergeable),
                "merge_status": p.get("mergeable_state"), "pipeline": pipeline, "pipeline_url": url,
                "options": "chosen at merge time on this provider", "description": p.get("body") or ""}

    def find(self, branch):
        owner = self.project.split("/")[0]
        q = urllib.parse.quote(f"{owner}:{branch}", safe="")
        return [self._pr(p, checks=False) for p in self.api(self.repo(f"/pulls?state=open&head={q}"))]

    def get(self, iid):
        return self._pr(self.api(self.repo(f"/pulls/{iid}")))

    def create(self, source, target, title, body, squash=False, remove_source=False, draft=False):
        p = self.api(self.repo("/pulls"), "POST",
                     {"head": source, "base": target, "title": title, "body": body, "draft": draft})
        return p.get("number")

    def undraft(self, iid):
        p = self.api(self.repo(f"/pulls/{iid}"))
        if p.get("draft"):
            self.gql("mutation($id:ID!){markPullRequestReadyForReview(input:{pullRequestId:$id})"
                     "{pullRequest{isDraft}}}", id=p["node_id"])

    def set_description(self, iid, body):
        self.api(self.repo(f"/pulls/{iid}"), "PATCH", {"body": body})

    def ci_jobs(self, sha):
        pages = self.api(self.repo(f"/commits/{sha}/check-runs?per_page=100"), paginate=True)
        pages = pages if isinstance(pages, list) else [pages]
        jobs = []
        for page in pages:
            for c in page.get("check_runs") or []:
                concl, st = c.get("conclusion"), c.get("status")
                status = ({"success": "success", "failure": "failed", "timed_out": "failed",
                           "cancelled": "canceled", "skipped": "skipped", "neutral": "success",
                           "action_required": "manual", "stale": "canceled"}.get(concl, concl or "failed")
                          if st == "completed" else ("pending" if st in ("queued", "waiting", "pending") else "running"))
                allow = concl == "neutral"
                cls = ("manual-or-skipped" if status in ("manual", "skipped") else
                       "allowed-to-fail" if allow else "required")
                jobs.append({"id": c.get("id"), "stage": (c.get("app") or {}).get("slug", "-"), "name": c.get("name"),
                             "status": status, "allow_failure": allow, "class": cls})
        status = self.api(self.repo(f"/commits/{sha}/status"))
        for s in status.get("statuses") or []:
            st = {"success": "success", "failure": "failed", "error": "failed"}.get(s.get("state"), "pending")
            jobs.append({"id": f"status:{s.get('context')}", "stage": "status", "name": s.get("context"),
                         "status": st, "allow_failure": False, "class": "required"})
        return {"pipeline": f"checks of {sha[:12]}" if jobs else None, "jobs": jobs, "downstream": []}

    def ci_trace(self, job):
        if str(job).startswith("status:"):
            raise Manual("a commit status has no log here; open its target URL")
        return self.api(self.repo(f"/actions/jobs/{job}/logs"), raw=True)

    def ci_retry(self, job):
        if str(job).startswith("status:"):
            raise Manual("a commit status cannot be retried here; re-run it in the system that posted it")
        old = self.api(self.repo(f"/actions/jobs/{job}"))
        self.api(self.repo(f"/actions/jobs/{job}/rerun"), "POST", {})
        jobs = self.api(self.repo(f"/actions/runs/{old['run_id']}/jobs?filter=latest&per_page=100"))
        new = next((j for j in jobs.get("jobs") or [] if j.get("name") == old.get("name")), {})
        return {"id": new.get("id"), "status": new.get("status"), "sha": new.get("head_sha"), "name": old.get("name")}

    THREADS = """query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){
      pullRequest(number:$number){reviewThreads(first:100){nodes{id isResolved path line
      comments(first:100){nodes{databaseId author{login} body createdAt updatedAt commit{oid}}}}}}}}"""

    def notes(self, iid):
        out = []
        for c in self.api(self.repo(f"/issues/{iid}/comments?per_page=100"), paginate=True):
            out.append({"id": c["id"], "discussion": f"c{c['id']}", "author": (c.get("user") or {}).get("login"),
                        "body": c.get("body") or "", "path": None, "line": None, "system": False,
                        "resolvable": False, "resolved": None, "created": c.get("created_at"),
                        "updated": c.get("updated_at"), "commit": None})
        for r in self.api(self.repo(f"/pulls/{iid}/reviews?per_page=100"), paginate=True):
            if not (r.get("body") or "").strip():
                continue
            out.append({"id": r["id"], "discussion": f"r{r['id']}", "author": (r.get("user") or {}).get("login"),
                        "body": r.get("body"), "path": None, "line": None, "system": False, "resolvable": False,
                        "resolved": None, "created": r.get("submitted_at"), "updated": r.get("submitted_at"),
                        "commit": r.get("commit_id"), "review_state": r.get("state")})
        owner, name = self.project.split("/", 1)
        data = self.gql(self.THREADS, owner=owner, name=name, number=int(iid))
        for t in data["repository"]["pullRequest"]["reviewThreads"]["nodes"]:
            for c in t["comments"]["nodes"]:
                out.append({"id": c["databaseId"], "discussion": t["id"], "author": (c.get("author") or {}).get("login"),
                            "body": c.get("body") or "", "path": t.get("path"), "line": t.get("line"),
                            "system": False, "resolvable": True, "resolved": t.get("isResolved"),
                            "created": c.get("createdAt"), "updated": c.get("updatedAt"),
                            "commit": (c.get("commit") or {}).get("oid")})
        return out

    def post_note(self, iid, body):
        c = self.api(self.repo(f"/issues/{iid}/comments"), "POST", {"body": body})
        return {"id": c.get("id"), "created": c.get("created_at"), "body": c.get("body")}

    def reply(self, iid, discussion, body):
        if discussion[:1] in ("c", "r") and discussion[1:].isdigit():
            return self.post_note(iid, body)
        q = """mutation($id:ID!,$body:String!){addPullRequestReviewThreadReply(input:{pullRequestReviewThreadId:$id,
               body:$body}){comment{databaseId createdAt}}}"""
        c = self.gql(q, id=discussion, body=body)["addPullRequestReviewThreadReply"]["comment"]
        return {"id": c["databaseId"], "created": c["createdAt"]}

    def resolve(self, iid, discussion):
        if discussion[:1] in ("c", "r") and discussion[1:].isdigit():
            die(f"{discussion} is a top-level comment, not a resolvable thread")
        q = "mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{id isResolved}}}"
        t = self.gql(q, id=discussion)["resolveReviewThread"]["thread"]
        return {"id": t["id"], "resolved": t["isResolved"]}

    def approvals(self, iid):
        latest = {}
        for r in self.api(self.repo(f"/pulls/{iid}/reviews?per_page=100"), paginate=True):
            if r.get("state") in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
                latest[(r.get("user") or {}).get("login")] = r.get("state")
        by = [u for u, s in latest.items() if s == "APPROVED"]
        return {"approved": bool(by) and "CHANGES_REQUESTED" not in latest.values(), "by": by}

    def me(self):
        return self.api("user").get("login")


class GitLab(Provider):
    kind = "gitlab"
    cli = "glab"

    def api(self, path, method="GET", body=None, paginate=False, raw=False, form=None):
        args = ["glab", "api", "--method", method, path]
        if paginate:
            args.append("--paginate")
        if form:
            args += ["--form", form]
        if body is not None:
            args += ["-H", "Content-Type: application/json", "--input", "-"]
        r = run(args, cwd=self.cwd, check=False, input=None if body is None else json.dumps(body))
        if r.returncode != 0:
            sys.stderr.write(r.stderr)
            die(f"glab api {method} {path} failed (exit {r.returncode})")
        if raw:
            return r.stdout
        return json_stream(r.stdout) if r.stdout.strip() else {}

    def signed_in(self):
        return run(["glab", "auth", "status", "--hostname", self.host], check=False).returncode == 0

    def mr(self, iid, rest=""):
        return f"projects/:id/merge_requests/{iid}{rest}"

    def _mr(self, m):
        hp = m.get("head_pipeline") or {}
        return {"iid": m.get("iid"), "url": m.get("web_url"), "author": (m.get("author") or {}).get("username"),
                "state": m.get("state"), "draft": m.get("draft"), "source": m.get("source_branch"),
                "target": m.get("target_branch"), "head": m.get("sha") or (m.get("diff_refs") or {}).get("head_sha"),
                "conflicts": m.get("has_conflicts"), "merge_status": m.get("detailed_merge_status"),
                "pipeline": hp.get("status") or "none", "pipeline_url": hp.get("web_url") or "",
                "options": f"squash={m.get('squash')} remove_source={m.get('force_remove_source_branch')}",
                "description": m.get("description") or ""}

    def find(self, branch):
        q = urllib.parse.quote(branch, safe="")
        return [self._mr(m) for m in self.api(f"projects/:id/merge_requests?state=opened&source_branch={q}")]

    def get(self, iid):
        return self._mr(self.api(self.mr(iid)))

    def create(self, source, target, title, body, squash=False, remove_source=False, draft=False):
        if draft and not DRAFT_TITLE.match(title):
            title = f"Draft: {title}"
        m = self.api("projects/:id/merge_requests", "POST",
                     {"source_branch": source, "target_branch": target, "title": title, "description": body,
                      "squash": squash, "remove_source_branch": remove_source})
        return m.get("iid")

    def undraft(self, iid):
        title = self.api(self.mr(iid)).get("title") or ""
        ready = DRAFT_TITLE.sub("", title)
        if ready and ready != title:
            self.api(self.mr(iid), "PUT", {"title": ready})

    def set_description(self, iid, body):
        self.api(self.mr(iid), "PUT", {"description": body})

    def ci_jobs(self, sha):
        pl = self.api(f"projects/:id/pipelines?sha={sha}&per_page=1&order_by=id&sort=desc")
        if not pl:
            return {"pipeline": None, "jobs": [], "downstream": []}
        pid = pl[0]["id"]
        jobs = []
        for j in self.api(f"projects/:id/pipelines/{pid}/jobs?per_page=100", paginate=True):
            manual = j.get("when") == "manual" or j.get("status") in ("manual", "skipped")
            cls = "manual-or-skipped" if manual else ("allowed-to-fail" if j.get("allow_failure") else "required")
            jobs.append({"id": j["id"], "stage": j.get("stage"), "name": j.get("name"), "status": j.get("status"),
                         "allow_failure": j.get("allow_failure"), "class": cls})
        down = [{"name": b.get("name"), "id": (b.get("downstream_pipeline") or {}).get("id"),
                 "status": (b.get("downstream_pipeline") or {}).get("status")}
                for b in self.api(f"projects/:id/pipelines/{pid}/bridges")]
        return {"pipeline": pid, "jobs": jobs, "downstream": down}

    def ci_trace(self, job):
        return self.api(f"projects/:id/jobs/{job}/trace", raw=True)

    def ci_retry(self, job):
        j = self.api(f"projects/:id/jobs/{job}/retry", "POST")
        return {"id": j.get("id"), "status": j.get("status"), "sha": (j.get("pipeline") or {}).get("sha"),
                "name": j.get("name")}

    def notes(self, iid):
        out = []
        for d in self.api(self.mr(iid, "/discussions?per_page=100"), paginate=True):
            for n in d.get("notes") or []:
                pos = n.get("position") or {}
                out.append({"id": n["id"], "discussion": d["id"], "author": (n.get("author") or {}).get("username"),
                            "body": n.get("body") or "", "path": pos.get("new_path"), "line": pos.get("new_line"),
                            "system": n.get("system"), "resolvable": n.get("resolvable"),
                            "resolved": n.get("resolved"), "created": n.get("created_at"),
                            "updated": n.get("updated_at"), "commit": n.get("commit_id")})
        return out

    def post_note(self, iid, body):
        n = self.api(self.mr(iid, "/notes"), "POST", {"body": body})
        return {"id": n.get("id"), "created": n.get("created_at"), "body": n.get("body")}

    def reply(self, iid, discussion, body):
        n = self.api(self.mr(iid, f"/discussions/{discussion}/notes"), "POST", {"body": body})
        return {"id": n.get("id"), "created": n.get("created_at")}

    def resolve(self, iid, discussion):
        d = self.api(self.mr(iid, f"/discussions/{discussion}"), "PUT", {"resolved": True})
        return {"id": d.get("id"), "resolved": all(n.get("resolved") for n in d.get("notes") or []
                                                   if n.get("resolvable"))}

    def approvals(self, iid):
        a = self.api(self.mr(iid, "/approvals"))
        return {"approved": a.get("approved"),
                "by": [(x.get("user") or {}).get("username") for x in a.get("approved_by") or []]}

    def me(self):
        return self.api("user").get("username")

    def upload(self, files):
        scan_before_publish(files)
        return [(f, self.api("projects/:id/uploads", "POST", form=f"file=@{f}").get("markdown")) for f in files]


KINDS = {"github": GitHub, "gitlab": GitLab, "manual": Provider}


def detect(cwd="."):
    url = git("-C", str(cwd), "remote", "get-url", remote_name(), check=False)
    host, project = parse_remote(url)
    kind = os.environ.get("TASK_PROVIDER") or (load_config().get("providers") or {}).get(host)
    if not kind:
        kind = "github" if "github" in host else "gitlab" if "gitlab" in host else "manual"
    if kind not in KINDS:
        die(f"unknown provider {kind!r}: use github, gitlab, or manual")
    p = KINDS[kind](str(cwd), host, project)
    if p.cli and not which(p.cli):
        die(f"the {p.cli} CLI is not installed; install it and sign in (`{p.cli} auth login`), "
            f"or set TASK_PROVIDER=manual")
    return p


def manual_exit(e):
    print(f"MANUAL: {e}")
    sys.exit(MANUAL_EXIT)


def main(argv):
    if argv[:1] != ["detect"] or len(argv) > 2:
        usage(__doc__)
    p = detect(argv[1] if len(argv) == 2 else ".")
    kv("PROVIDER", p.kind)
    kv("HOST", p.host or "-")
    kv("PROJECT", p.project or "-")
    kv("CLI", p.cli or "none")
    kv("SIGNED_IN", p.signed_in() if p.cli else "n/a")


if __name__ == "__main__":
    main(sys.argv[1:])
