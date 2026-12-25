"""Who does what in the active pipeline, so shared records fit the switch and a rolled-back copy."""

from __future__ import annotations

from core.pipeline_profiles import active_profile

TARGET = active_profile().target
PRODUCT = "agent-product-architect" if TARGET else "agent-product-innovation"
LISTING = "agent-seo-aeo-listing-optimizer" if TARGET else "agent-seo-marketplace"
QA_ACTOR = active_profile().qa_actor
# Who may ask to publish. From the switch only the Chief of Staff.
PUBLISHER = "agent-chief-of-staff" if TARGET else LISTING
