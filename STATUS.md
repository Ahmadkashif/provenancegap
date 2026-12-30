# Status: done

- **Tests:** `52 passed`
- **Demo:** `uv run provenancegap demo`

| # | Criterion | Evidence |
|---|---|---|
| 1 | Text becomes a chain | `test_a_text_becomes_a_chain`, `test_an_auction_names_the_buyer_not_the_house`, `test_a_seller_in_the_same_sentence_is_a_holder_too`, `test_dates` |
| 2 | Traps in the text | `test_full_stops_in_names_do_not_split`, `test_notes_life_dates_and_lots_are_not_holdings`, `test_odd_texts_do_not_crash` |
| 3 | War years | `test_war_gap` (eight cases), `test_a_loan_does_not_prove_ownership`, `test_continental_europe_comes_first` |
| 4 | Ancient works after 1970 | `test_after_1970` |
| 5 | Names only from the user's own list | `test_names`, `test_no_names_are_marked_unless_the_user_gives_a_list`, `test_a_bad_names_file_is_refused` |
| 6 | Wording | `test_nothing_is_called_stolen` |
| 7 | Scored against simple methods | `test_scores_on_the_hand_labels_match_the_results_file`, `study/results.json` |

## Known gaps

- The optional name list was tested only with made-up names.
- The 50 labels were made by the same AI assistant that wrote the rules. No second reader.
- One museum's texts only. 22 and 6 planted date cases.
- After the first scoring, only the display of two field endings was changed. The scores stayed the same. Reading errors seen in the labelled texts were left in place and are listed in the README.
- The museum's text may be out of date. The dump is from 2026-12-27.
