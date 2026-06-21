"""Shared PointLight component operation policy."""

from __future__ import annotations


LIGHT_COMPONENT_PROPERTY = "pointLightComponent"
LIGHT_COMPONENT_VALUE_KEYS = frozenset(
    {"intensity", "attenuationRadius", "sourceRadius", "lightColor"}
)

