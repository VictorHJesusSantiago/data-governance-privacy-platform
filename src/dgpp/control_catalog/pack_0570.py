"""Domain-specific operational controls for Education Workforce / Consent, rights request, impact, and approval lifecycle."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0570"
PACK_NAME = 'Education Workforce / Consent, rights request, impact, and approval lifecycle'
DOMAIN_CONTEXT = 'education workforce'
CONTROL_FAMILY = 'privacy_lifecycle'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0570-01",
        collection='privacy_requests',
        path='request_type',
        operator='one_of',
        expected=('access', 'deletion'),
        severity='high',
        objective='education workforce: use an explicit supported rights request type',
        recommendation='education workforce: Classify the request before routing it.',
    ),
    ControlCheck(
        check_id="DGC-0570-02",
        collection='privacy_requests',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='education workforce: keep request lifecycle state within approved transitions',
        recommendation='education workforce: Use the service decision workflow.',
    ),
    ControlCheck(
        check_id="DGC-0570-03",
        collection='privacy_requests',
        path='received_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='education workforce: preserve the request intake timestamp',
        recommendation='education workforce: Use the service timestamp.',
    ),
    ControlCheck(
        check_id="DGC-0570-04",
        collection='privacy_requests',
        path='due_in_days',
        operator='integer_range',
        expected=(1, 365),
        severity='medium',
        objective='education workforce: keep the operational due interval within its configured bound',
        recommendation='education workforce: Choose a supported review interval.',
    ),
    ControlCheck(
        check_id="DGC-0570-05",
        collection='privacy_requests',
        path='approval_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='education workforce: link a request to its scoped approval record',
        recommendation='education workforce: Create the linked approval with the request workflow.',
    ),
    ControlCheck(
        check_id="DGC-0570-06",
        collection='approvals',
        path='status',
        operator='one_of',
        expected=('pending', 'approved', 'denied'),
        severity='high',
        objective='education workforce: keep linked reviewer decisions in a supported approval state',
        recommendation='education workforce: Complete the approval workflow with an authorized reviewer.',
    ),
    ControlCheck(
        check_id="DGC-0570-07",
        collection='approvals',
        path='decision',
        operator='one_of',
        expected=(None, 'approve', 'deny'),
        severity='high',
        objective='education workforce: retain a supported outcome or an open human decision',
        recommendation='education workforce: Use the explicit approve or deny action.',
    ),
    ControlCheck(
        check_id="DGC-0570-08",
        collection='approvals',
        path='reason_code',
        operator='one_of',
        expected=(None, 'evidence_verified', 'scope_confirmed', 'not_in_scope', 'duplicate_request'),
        severity='medium',
        objective='education workforce: use a supported reason when an approval is decided',
        recommendation='education workforce: Select a reason code from the approval form.',
    ),
    ControlCheck(
        check_id="DGC-0570-09",
        collection='consents',
        path='status',
        operator='one_of',
        expected=('granted', 'withdrawn'),
        severity='medium',
        objective='education workforce: keep consent lifecycle labels explicit',
        recommendation='education workforce: Record a supported granted or withdrawn state.',
    ),
    ControlCheck(
        check_id="DGC-0570-10",
        collection='consents',
        path='captured_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='education workforce: preserve consent capture timestamps',
        recommendation='education workforce: Use the service timestamp for consent changes.',
    ),
    ControlCheck(
        check_id="DGC-0570-11",
        collection='impact_assessments',
        path='status',
        operator='one_of',
        expected=('draft', 'reviewed', 'approved'),
        severity='high',
        objective='education workforce: retain a human review lifecycle for impact records',
        recommendation='education workforce: Route the assessment through its review process.',
    ),
    ControlCheck(
        check_id="DGC-0570-12",
        collection='impact_assessments',
        path='dataset_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='education workforce: scope assessments to a same-organization dataset',
        recommendation='education workforce: Select a dataset before recording an assessment.',
    ),
    ControlCheck(
        check_id="DGC-0570-13",
        collection='exceptions',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='education workforce: keep exceptions within explicit approval states',
        recommendation='education workforce: Obtain a reason-coded decision from an authorized reviewer.',
    ),
)

def evaluate(snapshot, organization_id, *, cache=None):
    """Apply this domain pack to a minimized same-organization snapshot."""
    return evaluate_pack(
        PACK_ID,
        PACK_NAME,
        CONTROLS,
        snapshot,
        organization_id,
        cache=cache,
    )

__all__ = [
    "CONTROL_FAMILY",
    "CONTROLS",
    "DOMAIN_CONTEXT",
    "PACK_ID",
    "PACK_NAME",
    "PACK_VERSION",
    "evaluate",
]
