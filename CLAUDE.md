# CareerScore — Claude Instructions

The project's rules live in `skills/`, shared by every AI system and developer. They are imported here so they load automatically:

@skills/README.md

Then, before changing code, read the layer skill (`skills/web/SKILL.md` or `skills/api/SKILL.md`) and any matching local skill in `apps/web/skills/` or `apps/api/skills/`.

Do not add project rules to this file — add them to `skills/` so Claude and Gemini follow the same instructions.
