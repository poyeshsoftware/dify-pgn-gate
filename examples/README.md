# Three public fixtures and three editing checks

Open any file here as UTF-8. Copy the complete score into the input. All three are invented positions or lines. No player accounts or human tournament records were used. The same files run through the packaged Dify plugin and the Community Edition response tests.

| Fixture | What to watch for | One controlled change |
| --- | --- | --- |
| [nested.pgn](nested.pgn) | A knight develops on f6 only in a nested line. The final knight in the main game is on c6. | Replace Nf6 with Nf5. The position before the failure should have a white pawn on d4 and Black to move. |
| [repair.pgn](repair.pgn) | The line in parentheses must start with Black's reply to e4. | Change the impossible black e4 to c5. The main line should stay intact. |
| [corner.pgn](corner.pgn) | Play Ra3# on one board and Rb2 on another. Mark every possible escape. | Remove the mate suffix from the main move and check the suggested spelling. |

## A blind check for a teaching session

Cover the score and place the black king on a1, the white king on c1 and a white rook on b3. White moves. Try a3 and b2, resetting between tries. For each landing, mark a2, b1 and b2 as attacked, occupied or free. Then ask whether a1 is attacked. Black has no move in either diagram. Only the rook on a3 attacks a1.

[Try the same two choices with a keyboard](https://poyeshsoftware.github.io/board-study-lab/board-keys/). To see how changing the attacking piece affects the test, compare [the queen example in Chess Moment](https://boardgammon.com/chess/learn/check-mate-stalemate/). The comparison is optional. Poyesh Software publishes both the example site and this package.

## A limitation worth demonstrating

Copy a legal variation into the main line and change only the annotation in braces. The game can pass even when that comment is wrong. Treat a passing report as a replay of the moves, never as validation of the prose. Before sending a lesson to students, ask another editor to read the comments against the actual diagrams.
