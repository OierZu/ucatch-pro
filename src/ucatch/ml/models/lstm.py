"""Sequence LSTM (rainfall->streamflow window + static attributes). TODO (Phase 3, optional).

Anti-leakage requirement: normalise with means/stds of the fold's training catchments
and build sequences per catchment (never across the boundary between two catchments).
"""
