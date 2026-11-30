# Signature Gen

Launch the challenge in CTFd and open its Whale URL. The form previews a corporate signature using a small set of named mail-merge fields. Preview `{{ display_name }}` to see one field expand, then inspect the form's HTML for the legacy field name. Preview `{{ verification_stamp }}` to see the flag for this instance. Submit that value in CTFd while the instance is running.

The reference client performs the preview step. From this challenge directory run `python3 solution/solve.py INSTANCE_URL` with the URL displayed by Whale.

The simulation expands only the game's named fields in one pass and escapes the result for display. Unknown fields and general expressions stay as text. Whale supplies the stamp through `FLAG`. If that value is missing, requesting the stamp returns HTTP 503.
