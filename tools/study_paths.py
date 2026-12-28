"""Study-local search paths shared by pytest and the subprocess runner."""

# Extra modules are consulted only when their experiment is explicitly selected.
# Generic fixture/audit imports must NOT search all experiment directories.
DEPENDENCIES = {
    'compiled_byte_matching': ('finite_state_byte_dp', 'causal_byte_accounting'),
    'finite_state_byte_dp': ('causal_byte_accounting',),
    'root_connectivity': ('real_swedish',),
    'marker_free_compounds': ('compound_lattice',),
    'sentencepiece_compounds': ('compound_lattice',),
}
