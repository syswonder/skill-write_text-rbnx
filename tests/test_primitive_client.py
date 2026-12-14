# SPDX-License-Identifier: MIT
"""gRPC binding tests: Atlas service names map to generated Python stub classes."""

from __future__ import annotations

from write_text.primitive_client import _rpc_name, _stub_name


def test_fully_qualified_service_name_drops_proto_package_prefix():
    # Atlas reports robonix.contracts.<Service>; the generated class is
    # <Service>Stub because grpc_tools names classes without the package.
    assert (
        _stub_name("robonix.contracts.RobonixPrimitivePlotterTrajectory")
        == "RobonixPrimitivePlotterTrajectoryStub"
    )


def test_unqualified_service_name_is_unchanged():
    assert _stub_name("RobonixPrimitivePlotterGeometry") == (
        "RobonixPrimitivePlotterGeometryStub"
    )


def test_full_method_path_reduces_to_stub_attribute():
    assert (
        _rpc_name("/robonix.contracts.RobonixPrimitivePlotterTrajectory/Trajectory")
        == "Trajectory"
    )


def test_bare_method_name_is_unchanged():
    assert _rpc_name("Geometry") == "Geometry"
