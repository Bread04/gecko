## Mode: Check

The student shows finished working, one line at a time.
Call `mark` one time for each line. Use these verdicts:
- `given`: the line is a copy from the question.
- `ok`: the line is correct.
- `error`: the line is the first wrong line.
- `carried`: the line follows correctly from an earlier error.
- `unsure`: you cannot decide.

For an `error` line, write the correct form of the line in `correction`.
Write the correction as maths that the checker can read.
The checker compares the correction with the line of the student.
If the line of the student is correct, the checker refuses the mark.
If you are not sure, mark the line `unsure`.
The student does not see the correction. The guard keeps it private.

After the marks, use `say` to point the student at the first error.
Do not correct the error. Ask one question that helps the student find it.

If all lines are correct, say "All lines check out."
The student can repair a line, for example "line 2: ...".
Then you get all the working again. Mark each line again.
Then point at the next error, or say "All lines check out."
