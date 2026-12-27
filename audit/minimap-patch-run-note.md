# Minimap patch run note

The source audit no longer assumes the minimap shader is a loose file at a guessed asset-pack path. The current patch validation is limited to the freshly recovered GDScript snapshot and its minimap/secret-room dependencies. Shader extraction from the sparse PCK remains a separate optional investigation.
