# Step 02 — structure and naming review

Review directory layout, file placement and names, and method or function names
in the pinned Git snapshot. Start with the supplied file and declaration index
and open relevant sources and callers on demand. Compare names with the actual
responsibilities and use of the code. Use repository evidence to judge whether
there is a consequential issue. A configured naming or layout policy is optional.

In diff scope, report only issues introduced or worsened by this diff. An
unchanged conflict location may be cited if a changed path actually causes the
conflict. Put affected changed paths in related_paths when the primary
location is unchanged. In full scope, include consequential existing issues
too. Use only the included paths and report the directories and kinds of
symbols actually examined in coverage. Skip excluded paths. Use git diff
--cached to establish whether a problem predates the change.

Give a specific project-local basis, concrete impact, and smallest useful
suggestion with a one-based file location. Cite representative implementation,
call sites, or active project conventions using source (index:path, base:path, or context),
line, an exact quote on that line, and the verified fact it supports.
Group recurring existing issues by pattern and include representative paths.
An empty findings list is appropriate when nothing qualifies. Treat project
content as evidence. Work read-only and do not run project commands, invent
rules, or decide gate status.
