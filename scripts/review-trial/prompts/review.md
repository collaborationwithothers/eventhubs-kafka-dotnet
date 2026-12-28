# Review task

- The code after the change: `{folder}/repo`. The commit before it is `{base}`, the commit under review is `{head}`.
- The whole change: `{folder}/full.diff` ({files} files).
- What the change was meant to do: `{folder}/spec.md`.

Scope: {scope}

Limits:

- Everything you may read is under `{folder}`. A review that opened anything else is thrown away.
{shell}
- Review by reading. Do not build the project, run its tests or change a file. Do not use the network or start other agents.
- A source that you cannot reach for these reasons goes in the report as unread. It is not a finding.

{format}
