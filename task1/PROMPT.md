# zero-shot

```text
For each numbered CIS recommendation below, identify the Docker configuration object it directly governs. Return a JSON object with the exact recommendation IDs as keys and short object names as string values. Include each ID once. Use the same name for the same object across requirements. Name the object itself, such as a file, service, or setting. Output only JSON.

PDF excerpt:
{{excerpt}}
```

# few-shot

```text
For each numbered CIS recommendation below, identify the Docker configuration object it directly governs. Return a JSON object with the exact recommendation IDs as keys and short object names as string values. Include each ID once. Use the same name for the same object across requirements. Name the object itself, such as a file, service, or setting. Output only JSON.

Example excerpt:
9.1 Ensure the daemon socket is owned by root
9.2 Ensure the daemon socket has restrictive permissions
9.3 Ensure the container user is non-root
Example output:
{"9.1":"docker socket","9.2":"docker socket","9.3":"container user"}

Use only the IDs in the actual excerpt below.

PDF excerpt:
{{excerpt}}
```

# chain-of-thought

```text
For each numbered CIS recommendation below, identify the Docker configuration object it directly governs. Return a JSON object with the exact recommendation IDs as keys and short object names as string values. Include each ID once. Use the same name for the same object across requirements. Name the object itself, such as a file, service, or setting. Output only JSON.

For each line, identify what is being configured before choosing a name. Permissions and ownership belong to the file or socket they govern. Finally verify each ID and object name against its own line.

PDF excerpt:
{{excerpt}}
```

