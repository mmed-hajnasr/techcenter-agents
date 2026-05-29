"""Unit tests for step3_agents module."""

from unittest.mock import Mock

import pytest
from pydantic_ai.exceptions import ModelRetry

from techcenter_agents.agents.step3_agents import (
    Entity,
    Entitys,
    Graph,
    validate_graph_entities,
)


def test_validate_graph_entities_valid() -> None:
    """Test validator with valid graph."""
    entities = Entitys(
        entities=[
            Entity(name="user", description="User entity"),
            Entity(name="order", description="Order entity"),
        ]
    )

    graph = Graph(
        graph="graph LR\nuser -->|places| order", description="User places order"
    )

    ctx = Mock()
    ctx.deps = entities

    result = validate_graph_entities(ctx, graph)
    assert result.graph == "graph LR\nuser -->|places| order"


def test_validate_graph_entities_uppercase_relationship() -> None:
    """Test validator fixes uppercase relationships."""
    entities = Entitys(
        entities=[
            Entity(name="book", description="Book entity"),
            Entity(name="catalog", description="Catalog entity"),
        ]
    )

    graph = Graph(
        graph="graph LR\nbook -->|Listed In| catalog", description="Book in catalog"
    )

    ctx = Mock()
    ctx.deps = entities

    result = validate_graph_entities(ctx, graph)
    assert result.graph == "graph LR\nbook -->|listed in| catalog"


def test_validate_graph_entities_invalid_node() -> None:
    """Test validator raises ModelRetry for invalid nodes."""
    entities = Entitys(
        entities=[
            Entity(name="user", description="User entity"),
        ]
    )

    graph = Graph(
        graph="graph LR\nuser -->|places| order", description="User places order"
    )

    ctx = Mock()
    ctx.deps = entities

    with pytest.raises(ModelRetry) as exc_info:
        validate_graph_entities(ctx, graph)
    assert "order" in str(exc_info.value)


def test_validate_graph_entities_missing_graph_lr() -> None:
    """Test validator raises ModelRetry if graph doesn't start with 'graph LR'."""
    entities = Entitys(
        entities=[
            Entity(name="user", description="User entity"),
        ]
    )

    graph = Graph(graph="user -->|action| something", description="Invalid format")

    ctx = Mock()
    ctx.deps = entities

    with pytest.raises(ModelRetry) as exc_info:
        validate_graph_entities(ctx, graph)
    assert "graph LR" in str(exc_info.value)


def test_validate_graph_entities_invalid_edge_format() -> None:
    """Test validator raises ModelRetry for invalid edge format."""
    entities = Entitys(
        entities=[
            Entity(name="user", description="User entity"),
            Entity(name="order", description="Order entity"),
        ]
    )

    graph = Graph(graph="graph LR\nuser -> order", description="Invalid edge format")

    ctx = Mock()
    ctx.deps = entities

    with pytest.raises(ModelRetry) as exc_info:
        validate_graph_entities(ctx, graph)
    assert "Invalid edge format" in str(exc_info.value)
