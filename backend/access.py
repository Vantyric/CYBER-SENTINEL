"""Case permissions and source checks shared by HTTP readers and writers.

The backing identities are the immutable numeric User IDs. The pre-existing
assignment labels (owner, custody owner) never confer access.
"""

from fastapi import HTTPException
from sqlalchemy import Integer, and_, cast, func, or_, select, true

from . import auth
from .db import Alert, Evidence, Hunt, Incident, Lab, Report, User, audit

READ = ("manager", "editor", "reader")
WRITE = ("manager", "editor")


def _admin(u):
    # No user only occurs in trusted offline helpers, never on HTTP requests.
    return u is None or u.role == auth.ADMIN


def _allowed(u, scope):
    return _admin(u) or scope in auth.RIGHTS[u.role]


def case_filter(u, write=False):
    if _admin(u):
        return true()
    return Incident.data["_members"][str(u.id)].as_string().in_(WRITE if write else READ)


def case_ids(u, write=False):
    return select(Incident.id).where(case_filter(u, write))


def _has_all(db, name, allowed):
    """Use an anti-join so a hidden snapshot cannot affect search totals."""
    ids = Report.data["_sources"][name]
    if db.get_bind().dialect.name == "postgresql":
        items = func.jsonb_array_elements_text(ids).table_valued("value")
    else:
        items = func.json_each(ids).table_valued("value")
    return (
        ~select(1).select_from(items).where(cast(items.c.value, Integer).not_in(allowed)).exists()
    )


def visible(db, u, cls, write=False):
    """SQL predicate for list, filter, totals, exports, details and aggregates."""
    if _admin(u):
        return true()
    if cls is Incident:
        return case_filter(u, write)
    if cls is Alert:
        return or_(Alert.incident_id.is_(None), Alert.incident_id.in_(case_ids(u, write)))
    if cls is Evidence:
        return Evidence.incident_id.in_(case_ids(u, write))
    if cls is Lab:
        # Exercise summaries include evidence references and a case number.
        return and_(u.role != "Viewer", Lab.data["incident_id"].as_integer().in_(case_ids(u)))
    if cls is Report:
        # Old snapshots lack a trustworthy record of aggregate dependencies.
        # A formerly unassigned alert can become restricted after capture.
        # Both tables are append-only. Compare insertion IDs rather than event
        # times, which may be historical or affected by a local clock change.
        last_alert = Report.data["_sources"]["last_alert"].as_integer()
        later_assignment = (
            select(1)
            .select_from(Alert)
            .where(
                Alert.incident_id.is_not(None),
                Alert.incident_id.not_in(case_ids(u)),
                Alert.id <= last_alert,
                Alert.data["_linked_after_report"].as_integer() >= Report.id,
            )
            .exists()
        )
        return and_(
            Report.data["_sources"]["version"].as_integer() == 1,
            _has_all(db, "cases", case_ids(u)),
            _has_all(db, "alerts", select(Alert.id).where(visible(db, u, Alert))),
            _has_all(db, "evidence", select(Evidence.id).where(visible(db, u, Evidence))),
            or_(last_alert == 0, ~later_assignment),
        )
    return true()


def sources(db, u, scope, key, rows):
    """Capture the source boundary, including records counted outside the page."""
    result = dict(version=1, cases=[], alerts=[], evidence=[], last_alert=0)
    if scope in ("incidents", "alerts", "evidence"):
        if key:
            if scope == "incidents":
                result["cases"] = [key]
                result["alerts"] = rows["alert_ids"]
                result["evidence"] = [row["id"] for row in rows["evidence"]]
            else:
                result[scope] = [key]
        elif scope != "incidents":
            result[scope] = [row["id"] for row in rows["items"]]
    if scope in ("overview", "rules") or (not key and scope in ("incidents", "alerts", "evidence")):
        # Conservative boundary for aggregates: require all cases in scope then.
        result["cases"] = list(db.scalars(case_ids(u).order_by(Incident.id)))
        if scope in ("overview", "rules", "alerts"):
            result["last_alert"] = db.scalar(select(func.max(Alert.id))) or 0
    return result


def require_case(db, u, key, write=False):
    # The caller first checks its own resource role (including forensics).
    case = db.scalar(select(Incident).where(Incident.id == int(key), case_filter(u, write)))
    if case is None:
        raise HTTPException(404, "Record unavailable")
    return case


def require_evidence(db, u, key, write=False):
    auth.authorize(u, "evidence", write)
    obj = db.scalar(select(Evidence).where(Evidence.id == key, visible(db, u, Evidence, write)))
    if obj is None:
        raise HTTPException(404, "Record unavailable")
    return obj


def _membership(case, u):
    return "manager" if _admin(u) else case.data.get("_members", {}).get(str(u.id))


def _members(db, case):
    members = case.data.get("_members", {})
    result = {"manager": None, "readers": [], "editors": []}
    if members:
        for user in db.scalars(
            select(User).where(User.id.in_(map(int, members))).order_by(User.id)
        ):
            role = members[str(user.id)]
            if role == "manager":
                result[role] = user.username
            else:
                result[role + "s"].append(user.username)
    return result


def set_access(db, u, key, update):
    auth.authorize(u, "incidents", True)
    case = require_case(db, u, key)
    if _membership(case, u) != "manager":
        raise HTTPException(403, "Only the case manager or an administrator can manage access")
    if update.manager is None and (not _admin(u) or update.readers or update.editors):
        raise ValueError("Choose an enabled case manager")
    names = {}
    for role, group in (
        ("manager", [update.manager] if update.manager is not None else []),
        ("reader", update.readers),
        ("editor", update.editors),
    ):
        for name in group:
            if not name or name in names:
                raise ValueError("Use each username only once")
            names[name] = role
    members = {}
    for member in db.scalars(select(User).where(User.username.in_(names), User.enabled.is_(True))):
        role = names[member.username]
        if role == "manager" and not _allowed(member, "incidents"):
            raise ValueError("Choose an enabled case manager")
        if role == "editor" and not (_allowed(member, "incidents") or _allowed(member, "evidence")):
            raise ValueError("Choose an editor with case or evidence permissions")
        members[str(member.id)] = role
    if len(members) != len(names):
        raise ValueError("Check the exact usernames and account status")
    before = case.data.get("_members", {})
    case.data = {**case.data, "_members": members}
    audit(db, u.username, "incident.access", {"id": key, "before": before, "after": members})
    return {"ok": True}


def page(db, u, cls, rows, flags):
    """Project a page with at most one additional case-membership query."""
    links = None
    if not _admin(u):
        if cls is Hunt:
            refs = {key for row in rows for key in row.data.get("incident_ids", [])}
            links = set(db.scalars(case_ids(u).where(Incident.id.in_(refs)))) if refs else set()
        elif flags and cls in (Alert, Evidence):
            refs = {row.incident_id for row in rows if row.incident_id}
            links = (
                set(db.scalars(case_ids(u, True).where(Incident.id.in_(refs)))) if refs else set()
            )
    return [present(db, u, row, flags=flags, links=links) for row in rows]


def present(db, u, obj, *, detail=False, flags=True, links=None):
    """Project only authorized rows. Suppress internal ACL and query metadata."""
    row = obj.view()
    if isinstance(obj, Report):
        row.pop("_sources", None)
    if isinstance(obj, Alert):
        row.pop("_linked_after_report", None)
    if isinstance(obj, Incident):
        row.pop("_members", None)
        if u and u.role == "Viewer":
            row["timeline"] = [item for item in row["timeline"] if item["kind"] != "evidence"]
        if flags:
            role = _membership(obj, u)
            row["can_manage"] = role == "manager" and _allowed(u, "incidents")
            row["can_edit"] = role in WRITE and _allowed(u, "incidents")
            row["can_edit_evidence"] = role in WRITE and _allowed(u, "evidence")
            if detail:
                row["access"] = _members(db, obj) if row["can_manage"] else None
    if isinstance(obj, (Alert, Evidence)) and flags:
        row["can_edit"] = _allowed(u, obj.__tablename__) and (
            _admin(u)
            or not obj.incident_id
            or (
                obj.incident_id in links
                if links is not None
                else _membership(db.get(Incident, obj.incident_id), u) in WRITE
            )
        )
    if isinstance(obj, Hunt) and not _admin(u) and row.get("incident_ids"):
        if links is None:
            links = set(db.scalars(case_ids(u).where(Incident.id.in_(row["incident_ids"]))))
        row["incident_ids"] = [key for key in row["incident_ids"] if key in links]
    return row
