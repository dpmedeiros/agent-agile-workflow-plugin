"""Evaluate one trusted Engineering Evidence v1 snapshot without writing state."""

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime
import json
from pathlib import Path
import re
import sys


STAGES = ("design", "start", "production", "present", "accept")
DELIVERY_ACTIONS = ("merge", "publish", "deploy")
PREDECESSORS = {stage: STAGES[:index] for index, stage in enumerate(STAGES)}
PREDECESSORS.update(dict.fromkeys(DELIVERY_ACTIONS, STAGES), open_draft=())
ACTIONS = set(PREDECESSORS)
OBSERVATIONS = {"evidence", "review", "decision", "protection"}
EVENT_KINDS = OBSERVATIONS | {"finding", "disposition", "revocation", "exception", "presentation"}
ACCEPT_AND_PUBLISH = frozenset(("accept", "publish"))
CONTEXT = ("project", "work", "scope", "candidate", "target")
RULE_IDENTITY = ("policy", "revision", "obligation", "part")
BINDING = CONTEXT + RULE_IDENTITY
FINDING_BINDING = tuple(field for field in BINDING if field != "candidate")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z")


class InvalidSnapshot(ValueError):
    """An invalid input diagnostic contains only a fixed code."""


def require(condition):
    if not condition:
        raise InvalidSnapshot("invalid_snapshot")


def fields(value, required, optional=()):
    require(isinstance(value, dict))
    require(set(required) <= value.keys() <= set(required) | set(optional))


def identifier(value):
    require(isinstance(value, str) and bool(value.strip()) and value.isprintable())


def identifiers(values):
    require(isinstance(values, list))
    for value in values:
        identifier(value)
    require(len(values) == len(set(values)))


def enum(value, choices):
    identifier(value)
    require(value in choices)


def action_list(values):
    identifiers(values)
    require(set(values) <= ACTIONS)


def positive_integer(value):
    require(type(value) is int and value > 0)


def utc(value):
    identifier(value)
    require(TIMESTAMP.fullmatch(value) is not None)
    return datetime.fromisoformat(value.removesuffix("Z") + "+00:00")


def binding(value, names):
    return tuple(value[name] for name in names)


def validate_exception_rule(rule):
    fields(rule, ("role", "actions", "max_hours", "compensation"))
    identifier(rule["role"])
    identifier(rule["compensation"])
    action_list(rule["actions"])
    positive_integer(rule["max_hours"])


def validate_obligation(obligation):
    fields(obligation, ("id", "activity", "owner", "kind"),
           ("role", "count", "distinct_from", "exception", "correction_review", "disposition_role"))
    for field in ("id", "activity", "owner"):
        identifier(obligation[field])
    kind = obligation["kind"]
    enum(kind, OBSERVATIONS)
    if kind in {"decision", "review"}:
        require("role" in obligation)
        identifier(obligation["role"])
        positive_integer(obligation.get("count", 1))
        identifiers(obligation.get("distinct_from", []))
    else:
        require(not {"role", "count", "distinct_from"} & obligation.keys())
    if "exception" in obligation:
        require(kind in {"evidence", "review"})
        validate_exception_rule(obligation["exception"])
    for name in ("correction_review", "disposition_role"):
        if name in obligation:
            identifier(obligation[name])


def validate_settings(settings):
    fields(settings, (), ("allow_combined",))
    pairs = settings.get("allow_combined", [])
    require(isinstance(pairs, list) and len(pairs) <= 1)
    for pair in pairs:
        action_list(pair)
        require(frozenset(pair) == ACCEPT_AND_PUBLISH)


def validate_policy(policy):
    fields(policy, ("id", "revision", "digest", "rules"), ("settings",))
    for field in ("id", "revision", "digest"):
        identifier(policy[field])
    require(DIGEST.fullmatch(policy["digest"]) is not None)
    validate_settings(policy.get("settings", {}))
    if policy["rules"] is None:
        return
    require(isinstance(policy["rules"], list))
    obligations_by_id = {}
    for rule in policy["rules"]:
        fields(rule, ("require",), ("kinds", "risks"))
        for selector in ("kinds", "risks"):
            if selector in rule:
                identifiers(rule[selector])
        require(isinstance(rule["require"], dict) and rule["require"].keys() <= ACTIONS)
        for obligations in rule["require"].values():
            require(isinstance(obligations, list))
            for obligation in obligations:
                validate_obligation(obligation)
                require(obligation["id"] not in obligations_by_id)
                obligations_by_id[obligation["id"]] = obligation

    by_activity = defaultdict(list)
    for obligation in obligations_by_id.values():
        by_activity[obligation["activity"]].append(obligation)
    for obligation in obligations_by_id.values():
        if "correction_review" in obligation:
            review = obligations_by_id.get(obligation["correction_review"])
            require(review is not None and review["kind"] == "review")
        if "exception" in obligation:
            matches = by_activity[obligation["exception"]["compensation"]]
            require(len(matches) == 1 and matches[0] is not obligation
                    and matches[0]["kind"] in {"evidence", "protection"})


def validate_event(event):
    required = ("id", "source", "kind", "status", "at") + BINDING
    require(isinstance(event, dict) and "kind" in event)
    kind = event["kind"]
    enum(kind, EVENT_KINDS)
    by_kind = {
        "review": ("principal", "role", "session"),
        "decision": ("principal", "role", "actor_kind", "decision_action", "decision_target"),
        "finding": ("finding_type",),
        "exception": (
            "principal", "role", "actor_kind", "actions", "expires_at",
            "risk", "reason", "follow_up", "links",
        ),
        "revocation": ("links",),
        "disposition": ("links",),
        "presentation": ("links",),
    }
    required += by_kind.get(kind, ())
    optional = ("expires_at", "links")
    if kind in OBSERVATIONS:
        optional += ("supersedes",)
    if kind == "disposition":
        optional += ("principal", "role", "actor_kind")

    fields(event, required, optional)
    for name in ("id", "source") + BINDING:
        identifier(event[name])

    for field in ("principal", "role", "session", "decision_target", "supersedes", "risk", "follow_up"):
        if field in event:
            identifier(event[field])
    if "reason" in event:
        require(isinstance(event["reason"], str) and bool(event["reason"].strip()))
    if "actor_kind" in event:
        enum(event["actor_kind"], {"human", "agent"})
    if "decision_action" in event:
        enum(event["decision_action"], ACTIONS)
    if "finding_type" in event:
        enum(event["finding_type"], {"technical", "classification"})
    if "actions" in event:
        action_list(event["actions"])
    if "links" in event:
        identifiers(event["links"])
    if kind == "revocation":
        require(len(event["links"]) == 1)

    if kind in OBSERVATIONS:
        enum(event["status"], {"satisfied", "open", "failed"})
    else:
        require(event["status"] == ("failed" if kind == "finding" else "satisfied"))
    utc(event["at"])
    if "expires_at" in event:
        utc(event["expires_at"])


def validate_snapshot(value):
    require(isinstance(value, dict) and type(value.get("v")) is int)
    if value["v"] != 1:
        raise InvalidSnapshot("unknown_version")
    fields(value, ("v", "enrollment", "action", "checked_at", "history", "changes", "policies") + CONTEXT)
    for field in CONTEXT:
        identifier(value[field])
    enum(value["enrollment"], {"enrolled", "unenrolled", "unknown"})
    enum(value["action"], ACTIONS)
    utc(value["checked_at"])

    require(isinstance(value["changes"], list) and isinstance(value["policies"], list))
    for change in value["changes"]:
        fields(change, ("id", "kind", "risk"), ("acceptance_not_applicable",))
        identifier(change["id"])
        if "acceptance_not_applicable" in change:
            identifier(change["acceptance_not_applicable"])
        for name in ("kind", "risk"):
            if change[name] is not None:
                identifier(change[name])
    identifiers([change["id"] for change in value["changes"]])

    for policy in value["policies"]:
        validate_policy(policy)
    identifiers([policy["id"] for policy in value["policies"]])
    if value["enrollment"] == "enrolled":
        obligations = [
            obligation for policy in value["policies"] for rule in policy["rules"] or ()
            for stage in rule["require"].values() for obligation in stage
        ]
        roles = {obligation["role"] for obligation in obligations if "role" in obligation}
        require(all(roles.issuperset(obligation.get("distinct_from", ())) for obligation in obligations))

    history = value["history"]
    fields(history, ("id", "complete", "events"), ("submitted",))
    identifier(history["id"])
    require(type(history["complete"]) is bool and isinstance(history["events"], list))
    for event in history["events"]:
        validate_event(event)
    identifiers([event["id"] for event in history["events"]])
    if "submitted" in history:
        identifiers(history["submitted"])


def unique_object(entries):
    result = dict(entries)
    require(len(result) == len(entries))
    return result


def reject_constant(_value):
    raise InvalidSnapshot("invalid_snapshot")


def read_snapshot(path):
    value = json.loads(
        Path(path).read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
    )
    validate_snapshot(value)
    return value


@dataclass
class Requirement:
    policy: dict
    stage: str
    part: dict
    obligation: dict

    @property
    def key(self):
        return (self.policy["id"], self.policy["revision"], self.obligation["id"], self.part["id"])

    def report(self, status, code, events=()):
        result = dict(zip(RULE_IDENTITY, self.key))
        return dict(result, status=status, code=code, owner=self.obligation["owner"],
                    evidence=[event["id"] for event in events])


def requirements_for(snapshot, stages):
    for policy in snapshot["policies"]:
        for rule in policy["rules"] or ():
            for part in snapshot["changes"]:
                if ("kinds" in rule and part["kind"] not in rule["kinds"]
                        or "risks" in rule and part["risk"] not in rule["risks"]):
                    continue
                for action in stages:
                    for obligation in rule["require"].get(action, ()):
                        yield Requirement(policy, action, part, obligation)


def grant_identity(event):
    # A revoked native decision cannot return under a new normalized observation ID.
    return (
        event["project"], event["work"], event["source"], event["kind"],
        event.get("decision_action"), event.get("decision_target"),
    )


class History:
    def __init__(self, snapshot, *, before=None):
        self.checked_at = utc(snapshot["checked_at"] if before is None else before["at"])
        self.context = binding(snapshot, CONTEXT)
        self.events = {}
        self.order = {event["id"]: index for index, event in enumerate(snapshot["history"]["events"])}
        self.by_requirement = defaultdict(list)
        self.revoked = set()
        self.superseded = set()
        self.valid = snapshot["history"]["complete"]
        sessions = {}
        last_time = None
        for event in snapshot["history"]["events"]:
            if event is before:
                break
            time = utc(event["at"])
            if time > self.checked_at or (last_time is not None and time < last_time):
                self.valid = False
            last_time = time
            links = event.get("links", [])
            if any(link not in self.events for link in links):
                self.valid = False
            if "supersedes" in event:
                self.record_replacement(event)
            if event["kind"] == "revocation":
                self.record_revocation(event)
            if event["kind"] == "review":
                session_binding = binding(event, CONTEXT + ("principal", "role", "source"))
                previous = sessions.setdefault(event["session"], session_binding)
                if previous != session_binding:
                    self.valid = False
            self.events[event["id"]] = event
            self.by_requirement[binding(event, RULE_IDENTITY)].append(event)
        if before is None and "submitted" in snapshot["history"]:
            self.valid &= set(snapshot["history"]["submitted"]) == self.events.keys()

    def record_replacement(self, event):
        original = self.events.get(event["supersedes"])
        if (
            original is None
            or binding(original, BINDING) != binding(event, BINDING)
            or event["kind"] != original["kind"]
            or event.get("role") != original.get("role")
        ):
            self.valid = False
        else:
            self.superseded.add(original["id"])

    def record_revocation(self, event):
        original = self.events.get(event["links"][0])
        if (
            original is None
            or original["kind"] not in {"decision", "exception"}
            or binding(original, BINDING) != binding(event, BINDING)
        ):
            self.valid = False
        else:
            self.revoked.add(grant_identity(original))

    def current(self, event):
        return (
            binding(event, CONTEXT) == self.context
            and event["id"] not in self.superseded
            and grant_identity(event) not in self.revoked
            and ("expires_at" not in event or self.checked_at < utc(event["expires_at"]))
        )

    def findings(self, requirement):
        for event in self.by_requirement[requirement.key]:
            if event["kind"] == "finding" and all(
                event[name] == self.context[CONTEXT.index(name)]
                for name in ("project", "work", "scope", "target")
            ):
                yield event

    def dispositions(self, requirement, finding):
        for event in self.by_requirement[requirement.key]:
            if (
                event["kind"] == "disposition" and self.current(event)
                and binding(event, FINDING_BINDING) == binding(finding, FINDING_BINDING)
                and finding["id"] in event["links"]
                and self.order[event["id"]] > self.order[finding["id"]]
            ):
                yield event

    def corrective_reviews(self, requirement, finding, dispositions, proof_ids):
        for disposition in dispositions:
            if proof_ids is not None and disposition["id"] not in proof_ids:
                continue
            for link in disposition["links"]:
                if proof_ids is not None and link not in proof_ids:
                    continue
                review = self.events.get(link)
                if (
                    review is not None and review["status"] == "satisfied"
                    and finding["id"] in review.get("links", ())
                    and self.order[finding["id"]] < self.order[link] < self.order[disposition["id"]]
                    and valid_observation(review, requirement, self)
                ):
                    yield {**review, "disposition_id": disposition["id"]}


def valid_observation(event, requirement, history):
    obligation = requirement.obligation
    if (event["kind"] != obligation["kind"] or binding(event, RULE_IDENTITY) != requirement.key
            or not history.current(event)):
        return False
    if "role" in obligation and event["role"] != obligation["role"]:
        return False
    if event["kind"] == "decision":
        target = {
            "design": event["scope"], "start": event["scope"], "production": event["scope"],
            "present": event["candidate"], "accept": event["candidate"],
        }.get(requirement.stage, event["target"])
        return (
            event["actor_kind"] == "human"
            and event["decision_action"] == requirement.stage
            and event["decision_target"] == target
        )
    return True


def active_exception(event, requirement, history, action, applicable, findings, proof_ids):
    obligation = requirement.obligation
    rule = obligation.get("exception")
    if (
        rule is None or event["kind"] != "exception" or not history.current(event)
        or event["actor_kind"] != "human" or event["role"] != rule["role"]
        or action not in rule["actions"] or action not in event["actions"]
        or event["risk"] != requirement.part["risk"]
    ):
        return None
    duration = utc(event["expires_at"]) - utc(event["at"])
    if not 0 < duration.total_seconds() <= rule["max_hours"] * 3600:
        return None
    for link in event["links"]:
        if proof_ids is not None and link not in proof_ids:
            continue
        compensation = history.events.get(link)
        if compensation is None:
            continue
        key = binding(compensation, RULE_IDENTITY)
        required = applicable.get(key)
        if (
            required is not None and key != requirement.key
            and required.policy is requirement.policy
            and required.part is requirement.part
            and required.obligation["activity"] == rule["compensation"]
            and required.obligation["kind"] in {"evidence", "protection"}
            and not findings[key]
            and compensation["status"] == "satisfied"
            and valid_observation(compensation, required, history)
            and not any(
                previous["status"] == "failed" and valid_observation(previous, required, history)
                for previous in history.by_requirement[key]
            )
        ):
            # Carry the dependency with this option, outside the reviewer selection.
            return {**event, "compensation_id": link}
    return None


def select_observations(events, count):
    if any(len({event[field] for event in events}) < count for field in ("principal", "source")):
        return

    selected = []
    principals = set()
    sources = set()
    options = [iter(range(len(events) - count + 1))]
    while options:
        for index in options[-1]:
            event = events[index]
            if event["principal"] in principals or event["source"] in sources:
                continue
            selected.append(event)
            principals.add(event["principal"])
            sources.add(event["source"])
            if len(selected) == count:
                yield tuple(selected)
                release_observation(selected, principals, sources)
            else:
                options.append(iter(range(index + 1, len(events) - count + len(selected) + 1)))
                break
        else:
            options.pop()
            if selected:
                release_observation(selected, principals, sources)


def release_observation(selected, principals, sources):
    event = selected.pop()
    principals.remove(event["principal"])
    sources.remove(event["source"])


@dataclass
class EvidenceOptions:
    passed: list
    exceptions: list
    adverse: list
    count: int
    finding: dict | None = None

    def groups(self):
        if self.count == 1:
            yield from ((event,) for event in self.passed)
        else:
            yield from select_observations(self.passed, self.count)
        yield from ((event,) for event in self.exceptions)


def finding_requirements(applicable, history, proof_ids):
    unresolved = defaultdict(list)
    corrections = []
    for key, requirement in applicable.items():
        for finding in history.findings(requirement):
            dispositions = history.dispositions(requirement, finding)
            if finding["finding_type"] == "classification":
                role = requirement.obligation.get("disposition_role")
                if role is not None and any(
                    event.get("actor_kind") == "human" and "principal" in event
                    and event.get("role") == role for event in dispositions
                ):
                    continue
            else:
                policy, revision, obligation, part = key
                review_id = requirement.obligation.get("correction_review", obligation)
                reviewer = applicable.get((policy, revision, review_id, part))
                if reviewer is not None and reviewer.obligation["kind"] == "review":
                    reviews = list(history.corrective_reviews(reviewer, finding, dispositions, proof_ids))
                    if reviews:
                        # Closure uses the review's separation rules at the affected stage.
                        corrections.append((replace(reviewer, stage=requirement.stage),
                                            EvidenceOptions(reviews, [], [], 1, finding)))
                        continue
            unresolved[key].append(finding)
    return unresolved, corrections


def combined_pairs(snapshot):
    pairs = []
    for policy in snapshot["policies"]:
        if policy["rules"] is not None:
            pairs = policy.get("settings", {}).get("allow_combined", pairs)
    return {frozenset(pair) for pair in pairs}


def contradicts(left, left_event, right, right_event, pairs, history, acceptance_proofs):
    for decision, earlier, proof in ((left_event, right, right_event), (right_event, left, left_event)):
        accepted = acceptance_proofs.get(decision["id"])
        if accepted is not None and earlier.stage in PREDECESSORS["accept"]:
            if proof["id"] not in accepted:
                return True
            if any(field in proof and proof[field] not in accepted
                   for field in ("compensation_id", "disposition_id")):
                return True

    if "exception" in (left_event["kind"], right_event["kind"]):
        return False

    left_role = left.obligation.get("role")
    right_role = right.obligation.get("role")
    if left_role and right_role and left.key != right.key:
        requires_separation = (
            left_role in right.obligation.get("distinct_from", ())
            or right_role in left.obligation.get("distinct_from", ())
        )
        if requires_separation and left_event["principal"] == right_event["principal"]:
            return True

    if left_event["kind"] == right_event["kind"] == "decision" and left_event["source"] == right_event["source"]:
        pair = frozenset((left.stage, right.stage))
        if left_event["principal"] != right_event["principal"] or (left.stage != right.stage and pair not in pairs):
            return True

    for later, decision, earlier, proof in ((left, left_event, right, right_event),
                                            (right, right_event, left, left_event)):
        if decision["kind"] != "decision":
            continue
        needs_prior_proof = (
            later.stage == "accept" and earlier.stage == "present"
            or earlier.stage == "accept" and earlier.stage in PREDECESSORS[later.stage]
        )
        combined = proof["kind"] == "decision" and decision["source"] == proof["source"]
        if needs_prior_proof and not combined and history.order[proof["id"]] >= history.order[decision["id"]]:
            return True
    return False


def compatible_groups(required, candidates, pairs, history, acceptance_proofs):
    """Return a compatible selection or the rows involved in an unsatisfiable conflict."""
    selected = []
    option_stack = []
    conflict_stack = []
    while True:
        index = len(selected)
        if index == len(required):
            return selected, set()
        if index == len(option_stack):
            option_stack.append(candidates[index].groups())
            conflict_stack.append(set())
        for group in option_stack[index]:
            conflicts = {
                previous
                for previous, prior_group in enumerate(selected)
                if any(contradicts(required[index], event, required[previous], chosen,
                                   pairs, history, acceptance_proofs)
                       for event in group for chosen in prior_group)
            }
            if not conflicts:
                selected.append(group)
                break
            conflict_stack[index].update(conflicts)
        else:
            conflicts = conflict_stack[index] | {index}
            earlier = [previous for previous in conflicts if previous < index]
            if not earlier:
                return None, conflicts
            # Rows outside the conflict cannot make another option viable.
            previous = max(earlier)
            conflict_stack[previous].update(conflicts - {previous})
            del option_stack[previous + 1:]
            del conflict_stack[previous + 1:]
            del selected[previous:]


def report_selection(required, candidates, reports, snapshot, history, acceptance_proofs):
    pairs = combined_pairs(snapshot)
    blocked_findings = defaultdict(list)
    while required:
        selected, conflicts = compatible_groups(required, candidates, pairs, history, acceptance_proofs)
        if selected is not None:
            closures = defaultdict(list)
            for requirement, group, options in zip(required, selected, candidates):
                if options.finding is not None:
                    review = group[0]
                    key = binding(options.finding, RULE_IDENTITY)
                    closures[key].extend((review["id"], review["disposition_id"]))
                    continue
                if group[0]["kind"] == "exception":
                    waiver = group[0]
                    compensation = history.events[waiver["compensation_id"]]
                    evidence = (*options.adverse, waiver, compensation)
                    report = requirement.report("excepted", "valid_exception", evidence)
                else:
                    report = requirement.report("satisfied", "satisfied", group)
                reports[requirement.key] = report
            for key, proof in closures.items():
                report = reports[key]
                if report["status"] in {"satisfied", "excepted"}:
                    report["evidence"] = list(dict.fromkeys((*report["evidence"], *proof)))
            break

        closure_conflicts = {index for index in conflicts if candidates[index].finding is not None}
        if closure_conflicts:
            # Report the finding and check whether the other evidence qualifies on its own.
            for index in closure_conflicts:
                finding = candidates[index].finding
                blocked_findings[binding(finding, RULE_IDENTITY)].append(finding["id"])
            conflicts = closure_conflicts
        else:
            for index in conflicts:
                requirement = required[index]
                reports[requirement.key] = requirement.report("open", "invalid_evidence")
        required = [requirement for index, requirement in enumerate(required) if index not in conflicts]
        candidates = [options for index, options in enumerate(candidates) if index not in conflicts]

    for key, findings in blocked_findings.items():
        report = reports[key]
        adverse = report["evidence"] if report["status"] == "failed" else []
        report.update(status="failed", code="failed_evidence", evidence=[*adverse, *findings])


def accepted_proofs(snapshot, requirement, event, history):
    presentations = [
        history.events[link] for link in event.get("links", ())
        if link in history.events and history.events[link]["kind"] == "presentation"
    ]
    if len(presentations) != 1:
        return None
    presentation = presentations[0]
    if (binding(presentation, BINDING) != binding(event, BINDING) or not history.current(presentation)
            or history.order[presentation["id"]] >= history.order[event["id"]]):
        return None

    proof_ids = frozenset(presentation["links"])
    for cutoff, action in ((presentation, "present"), (event, "accept"), (None, snapshot["action"])):
        window = History(snapshot, before=cutoff) if cutoff is not None else history
        if not window.valid:
            return None
        reports = evaluate_rules(snapshot, window, acceptance=(requirement, event),
                                 proof_ids=proof_ids, action=action)
        if any(report["status"] not in {"satisfied", "excepted"} for report in reports):
            return None
        # A new failure changes what the owner must see even under the same waiver.
        selected_ids = {link for report in reports for link in report["evidence"] if link != event["id"]}
        if selected_ids != proof_ids:
            return None
    return proof_ids


def evaluate_rules(snapshot, history, *, acceptance=None, proof_ids=None, action=None):
    action = snapshot["action"] if action is None else action
    stages = (*PREDECESSORS[action], action) if acceptance is None else PREDECESSORS["accept"]
    applicable = {requirement.key: requirement for requirement in requirements_for(snapshot, stages)}
    findings, corrections = finding_requirements(applicable, history, proof_ids)
    reports = {}
    required = []
    candidates = []
    acceptance_proofs = {}
    for key, requirement in applicable.items():
        events = history.by_requirement[key]
        qualified = [event for event in events if valid_observation(event, requirement, history)]
        if requirement.stage == "accept" and requirement.obligation["kind"] == "decision":
            for event in qualified:
                if event["status"] != "satisfied":
                    continue
                accepted = accepted_proofs(snapshot, requirement, event, history)
                if accepted is not None:
                    acceptance_proofs[event["id"]] = accepted
            qualified = [event for event in qualified
                         if event["status"] != "satisfied" or event["id"] in acceptance_proofs]
        passed = [event for event in qualified if event["status"] == "satisfied"]
        adverse = [event for event in qualified if event["status"] == "failed"]
        exceptions = []
        if not findings[key] and "exception" in requirement.obligation:
            for event in events:
                if proof_ids is not None and event["id"] not in proof_ids:
                    continue
                waiver = active_exception(event, requirement, history, action, applicable, findings, proof_ids)
                if waiver is not None:
                    exceptions.append(waiver)

        if (findings[key] or adverse) and not exceptions:
            reports[key] = requirement.report("failed", "failed_evidence", (*findings[key], *adverse))
            continue

        if adverse:
            passed = []
        if proof_ids is not None:
            passed = [event for event in passed if event["id"] in proof_ids]
        options = EvidenceOptions(passed, exceptions, adverse, requirement.obligation.get("count", 1))
        if next(options.groups(), None) is None:
            code = "missing_evidence" if not events or qualified else "invalid_evidence"
            reports[key] = requirement.report("open", code, passed)
            continue

        required.append(requirement)
        candidates.append(options)

    if acceptance is not None:
        # Apply separation and combination constraints to the decision at the history cutoff.
        requirement, event = acceptance
        required.append(requirement)
        candidates.append(EvidenceOptions([event], [], [], 1))

    for requirement, options in corrections:
        required.append(requirement)
        candidates.append(options)

    report_selection(required, candidates, reports, snapshot, history, acceptance_proofs)
    return list(reports.values()) if acceptance is not None else [reports[key] for key in applicable]


def error(code):
    policy_errors = {
        "unknown_enrollment", "missing_policy", "missing_action_authority", "missing_acceptance_authority",
    }
    owner = "policy-administrator" if code in policy_errors else "coordinator"
    return {"code": code, "owner": owner}


def decision_parts(snapshot, stage):
    return {
        requirement.part["id"] for requirement in requirements_for(snapshot, (stage,))
        if requirement.obligation["kind"] == "decision"
    }


def evaluate(snapshot):
    report = {name: snapshot[name] for name in CONTEXT + ("action", "checked_at", "v")}
    report.update(history=snapshot["history"]["id"], rules=[], errors=[])
    enrollment = snapshot["enrollment"]
    if enrollment == "unenrolled":
        report["status"] = "unenrolled"
        return report
    if enrollment == "unknown":
        report.update(status="blocked", errors=[error("unknown_enrollment")])
        return report

    if not snapshot["policies"] or any(policy["rules"] is None for policy in snapshot["policies"]):
        report["errors"].append(error("missing_policy"))
    if not snapshot["changes"] or any(None in (part["kind"], part["risk"]) for part in snapshot["changes"]):
        report["errors"].append(error("unresolved_classification"))
    action = snapshot["action"]
    if not report["errors"] and (action == "accept" or action in DELIVERY_ACTIONS):
        acceptance_parts = decision_parts(snapshot, "accept")
        required_parts = {part["id"] for part in snapshot["changes"] if "acceptance_not_applicable" not in part}
        if not required_parts <= acceptance_parts or (action == "accept" and not acceptance_parts):
            report["errors"].append(error("missing_acceptance_authority"))
        if action in DELIVERY_ACTIONS and not decision_parts(snapshot, action):
            report["errors"].append(error("missing_action_authority"))
    history = History(snapshot)
    if not history.valid:
        report["errors"].append(error("incomplete_history"))
    report["rules"] = evaluate_rules(snapshot, history)
    allowed = not report["errors"] and all(
        rule["status"] in {"satisfied", "excepted", "inapplicable"} for rule in report["rules"]
    )
    report["status"] = "eligible" if allowed else "blocked"
    return report


def main(arguments=None):
    if arguments is None:
        arguments = sys.argv[1:]
    try:
        require(len(arguments) == 2 and arguments[0] == "check")
        report = evaluate(read_snapshot(arguments[1]))
    except InvalidSnapshot as exc:
        report = {"v": 1, "status": "blocked", "rules": [], "errors": [error(str(exc))]}
        exit_status = 2
    except (OSError, ValueError, OverflowError, RecursionError):
        report = {"v": 1, "status": "blocked", "rules": [], "errors": [error("invalid_snapshot")]}
        exit_status = 2
    else:
        exit_status = int(report["status"] == "blocked")
    print(json.dumps(report, sort_keys=True))
    return exit_status


if __name__ == "__main__":
    sys.exit(main())
