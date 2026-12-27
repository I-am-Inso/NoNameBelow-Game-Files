# Minimap reveal audit scope

This audit is limited to the original Google Play APK set (version 1.0.0, versionCode 60).

Target behavior under investigation:
- Show all ordinary generated floor and wall geometry on the minimap immediately when a floor is entered.
- Keep secret-room concealment intact until the game reveals the secret room.
- Do not change world fog of war, live visibility, enemy/chest discovery rules, dungeon generation, movement, or combat.
- Preserve the minimap UI's existing collapse preference and presentation behavior unless a separate requirement is approved.

The audit workflow also recovers the original minimap shader so RGBA channel semantics can be checked before modifying the GDScript snapshot producer.
