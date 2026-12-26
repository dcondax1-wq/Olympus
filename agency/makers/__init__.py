"""The makers behind `python -m agency.deliver` (lane a-ops, 2026-12-26): one small function per service.

A maker is `make(job, out) -> str` : it writes its files into the folder `out` and returns one plain line for the table.
It raises CannotMake("plain reason") when the intake lacks something it needs. Add a service: write the function, add one line to
SERVICES in agency/makers/registry.py and one entry in tools/web_public/agency/ops/services.json.
"""


class CannotMake(Exception):
    """A step that could not be made; the text is shown in the table and on the run sheet, in plain words."""
