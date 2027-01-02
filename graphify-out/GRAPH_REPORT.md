# Graph Report - uniweg  (2027-01-02)

## Corpus Check
- 160 files · ~83,982 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 4, .example 1, .csv 1)

## Summary
- 2190 nodes · 6001 edges · 114 communities (98 shown, 16 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 438 edges (avg confidence: 0.91)
- Token cost: 474,715 input · 0 output

## Community Hubs (Navigation)
- Ranking rule tests
- Ranking rules and backend languages
- Answer evaluation
- Understanding a question
- Explore page and sliders
- Extraction schema
- Interface building blocks and pages
- Chat model and quota
- Storing and approving values
- Database commands and settings
- API client and question history
- Degrees and fields config
- Profile form and grades
- Hybrid search and index
- Requirement value types
- SQL queries
- FastAPI app setup
- Interface languages
- Chunking pages
- Answer checks and prompt
- Ranking programs
- Fetching sources
- Search design and Hit@5
- Ask flow
- Answer key files
- Retrieval evaluation
- Map of Germany
- Ranking evaluation
- Downloader tests
- Number and date checks
- Fetch tests
- Design decisions
- Extraction evaluation tests
- Migrations and example data
- Polite downloader
- Config catalog
- Profile model and Bavarian grade
- PDF text
- API tests
- Programme list page
- Embedding model
- Text extraction command
- Universities in the search config
- PDF tests
- Review API
- Contradictions between sources
- Notation of values
- Extraction run
- HTML text
- HTML text tests
- Docker Compose
- Value parsing tests
- Extraction prompt
- Search dictionary
- Approved facts for answers
- Extraction test setup
- Language API tests
- Extraction evaluation
- RAG skeleton
- Cited answers
- Rank API
- Answer key and measurements
- Quote check
- README and project overview
- Search fields config
- Source download notes
- Extraction flow and human approval
- Evidence tests
- Intakes
- Text extraction notes
- Source list
- Data model
- Quota message tests
- New programs
- Ranking engine notes
- tests/conftest.py
- Home university config
- parametrize
- FakeWeb
- Question history notes
- Wrong matches
- get_today()
- _without_running_lines()
- extraction.yaml
- extra_exam
- application_deadline
- application_route
- application_start
- availability
- early_application
- english
- entrance_exam
- funding
- german
- min_grade
- research_proposal
- school_diploma
- subject_ects
- supervisor
- total_ects
- tuition_non_eu
- uni_assist
- Reading
- api()
- test_failing_model_gives_a_clear_error_w
- uniweg-backend

## God Nodes (most connected - your core abstractions)
1. `t()` - 67 edges
2. `t()` - 60 edges
3. `load_catalog()` - 59 edges
4. `master()` - 56 edges
5. `Kararlar` - 56 edges
6. `Status` - 45 edges
7. `requirement()` - 34 edges
8. `parse_value()` - 33 edges
9. `understand()` - 31 edges
10. `get_settings()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `load_approved()` --implements--> `Tek transaction: ya hepsi ya hiçbiri`  [INFERRED]
  backend/app/approved.py → docs/learning/12-approved-values.md
- `"1.500" binlik nokta` --references--> `numbers_in()`  [INFERRED]
  docs/learning/13-review-and-audit.md → backend/app/domain/evidence.py
- `_evaluate_program()` --implements--> `Alan eşleşmesi`  [INFERRED]
  backend/app/domain/ranking.py → docs/decisions.md
- `_language()` --implements--> `Dil belgeleri çevrilmiyor`  [INFERRED]
  backend/app/domain/rules.py → docs/decisions.md
- `_tuition()` --implements--> `Ücret kuralı`  [INFERRED]
  backend/app/domain/rules.py → docs/decisions.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **LangChain soru-cevap zinciri** — docs_learning_03_rag_skeleton_huggingfaceembeddings, docs_learning_03_rag_skeleton_baseretriever, docs_learning_03_rag_skeleton_chatprompttemplate, docs_learning_03_rag_skeleton_init_chat_model, docs_learning_03_rag_skeleton_stroutputparser, docs_decisions_kaynaksız_cevap_gösterilmez [EXTRACTED 1.00]
- **Hit@5'i yükseltme deneyleri** — docs_learning_09_evaluation_recall_30, docs_learning_09_evaluation_deney_1_reranker, docs_learning_09_evaluation_deney_2_kucuk_reranker, docs_learning_09_evaluation_deney_3_modelsiz_iyilestirme, docs_learning_07_retrieval_hit_5 [EXTRACTED 1.00]
- **Yanlış "tutuyor"u önleyen kurallar** — docs_learning_10_ranking_check_yanlis_tutuyor, docs_learning_06_answer_key_and_extraction_insan_onayi, docs_learning_10_ranking_check_belirsiz, docs_learning_13_review_and_audit_istenmeyen_dil_kurtarmaz, docs_learning_13_review_and_audit_onayin_dusmesi [INFERRED 0.85]
- **Kaynaktan aramaya veri hattı** — docs_learning_04_source_download_sources_csv, docs_learning_04_source_download_kaynak_indirme, docs_learning_04_source_download_snapshots, docs_learning_05_text_extraction_metin_çıkarma, docs_learning_02_data_and_sql_source_versions, docs_learning_02_data_and_sql_chunks [INFERRED 0.95]
- **LLM yazar, Python kontrol eder** — docs_learning_06_answer_key_and_extraction_alinti_kontrolu, docs_learning_06_answer_key_and_extraction_deger_alintinin_icinde_kontrolu, docs_learning_08_answers_kaynak_kontrolu, docs_learning_08_answers_sayi_ve_tarih_kontrolu, docs_learning_08_answers_celiski_kontrolu, docs_learning_09_evaluation_yarim_cevap [INFERRED 0.95]

## Communities (114 total, 16 thin omitted)

### Community 0 - "Ranking rule tests"
Cohesion: 0.08
Nodes (79): Status, use_language(), deadline(), language(), master(), program(), requirement(), testdaf() (+71 more)

### Community 1 - "Ranking rules and backend languages"
Cohesion: 0.06
Nodes (50): catalog(), check_max_grade(), GradeCheck, applicable_dates(), _availability(), Context, _covers(), _dated() (+42 more)

### Community 2 - "Answer evaluation"
Cohesion: 0.06
Nodes (40): agreement(), _compare_with_person(), EvalQuestion, _has_scores(), human_sheet(), judge(), measure(), Numbers (+32 more)

### Community 3 - "Understanding a question"
Cohesion: 0.06
Nodes (47): _find(), _find_any(), folded(), load_search_config(), _match_lengths(), _of_the_applicant(), Overview, _programs_meant() (+39 more)

### Community 4 - "Explore page and sliders"
Cohesion: 0.07
Nodes (58): Keşfet, Bir adım ilerlersen kaç program açılır, Deneme profili, Elek (dört sürgü), Ücret basamakları (max_tuition), Catalog, allSections(), applyTrial() (+50 more)

### Community 5 - "Extraction schema"
Cohesion: 0.06
Nodes (52): Candidate, _judge(), reject(), _link_alternatives(), _not_required(), Answer, _answer_model(), _availability() (+44 more)

### Community 6 - "Interface building blocks and pages"
Cohesion: 0.09
Nodes (49): Accept-Language başlığı, DE / EN / TR menüsü, request(), App(), currentLanguage(), LANGUAGES, t(), AskPage() (+41 more)

### Community 7 - "Chat model and quota"
Cohesion: 0.06
Nodes (24): complete_reply(), Quota, read_quota(), structured_output(), checked(), UnusableReply, wait_for_quota(), chat() (+16 more)

### Community 8 - "Storing and approving values"
Cohesion: 0.11
Nodes (28): differing(), load_approved(), _own_value(), _same_value(), _store(), read(), Expected, _expected() (+20 more)

### Community 9 - "Database commands and settings"
Cohesion: 0.10
Nodes (21): main(), main(), find_facts(), main(), main(), source_texts(), _chosen_programs(), main() (+13 more)

### Community 10 - "API client and question history"
Cohesion: 0.06
Nodes (35): Answer, api, ApiProfile, Certificate, Evidence, Grade, Quote, RankResponse (+27 more)

### Community 11 - "Degrees and fields config"
Cohesion: 0.05
Nodes (44): draft, fields, label, degrees, bachelor, doctorate, master, draft (+36 more)

### Community 12 - "Profile form and grades"
Cohesion: 0.10
Nodes (39): DegreeKey, CEFR, EDUCATION_LABELS, EducationProps, englishTests(), FEE_LIMITS, feeLabel(), germanGradeOf() (+31 more)

### Community 13 - "Hybrid search and index"
Cohesion: 0.08
Nodes (20): insert_chunks(), search_chunks(), _vector(), Chunk, index_sources(), test_only_the_newest_version_of_a_source_is_searched(), test_source_removed_from_the_list_is_retired_but_kept(), ByFirstLetter (+12 more)

### Community 14 - "Requirement value types"
Cohesion: 0.09
Nodes (19): AvailabilityValue, Cefr, DateEntry, DateValue, DSH, EarlyApplicationValue, EctsValue, GradeValue (+11 more)

### Community 15 - "SQL queries"
Cohesion: 0.10
Nodes (23): add_source_version(), count_programs_by_degree(), delete_all_chunks(), get_latest_snapshot(), get_program_degree(), get_source_content(), insert_requirement(), insert_snapshot() (+15 more)

### Community 16 - "FastAPI app setup"
Cohesion: 0.09
Nodes (10): get_connection(), _is_local_host(), _is_loopback_ip(), require_local(), create_app(), get_rag(), lifespan(), load_embeddings() (+2 more)

### Community 17 - "Interface languages"
Cohesion: 0.11
Nodes (23): de, en, current, find(), loadLanguage(), locale(), lowerCase(), saveLanguage() (+15 more)

### Community 18 - "Chunking pages"
Cohesion: 0.11
Nodes (23): _cells(), _number_pages(), _pack(), _split_row(), _split_section(), _split_table(), split(), test_headings_without_text_give_no_chunk() (+15 more)

### Community 19 - "Answer checks and prompt"
Cohesion: 0.12
Nodes (24): checked_claims(), cited_numbers(), format_sources(), load_chat_model(), Settings, page(), _requirement(), _settings() (+16 more)

### Community 20 - "Ranking programs"
Cohesion: 0.16
Nodes (20): _apply_alternatives(), Check, CheckChange, compare(), Deadline, _evaluate_program(), _nearest_deadline(), Program (+12 more)

### Community 21 - "Fetching sources"
Cohesion: 0.17
Nodes (12): Page, fetch_all(), _fetch_one(), main(), PageGetter, _print(), _read_manual_file(), Result (+4 more)

### Community 22 - "Search design and Hit@5"
Cohesion: 0.11
Nodes (19): _word_query(), Reranker, B6: Arama (retrieval), EXPLAIN ANALYZE, GIN index (kelimeler), Hit@5, Kelime araması, Nadirlik ağırlığı (IDF) (+11 more)

### Community 23 - "Ask flow"
Cohesion: 0.12
Nodes (11): ask_question(), find_facts(), AskRequest, explain(), Answer, ask(), Conflict, hide_personal_data() (+3 more)

### Community 24 - "Answer key files"
Cohesion: 0.19
Nodes (20): add_missing_programs(), AnswerKeyError, fields_to_fill(), _links(), main(), _needs_certificate(), _program_block(), read_answer_key() (+12 more)

### Community 25 - "Retrieval evaluation"
Cohesion: 0.16
Nodes (16): evaluate(), GoldPassage, Hit, load_questions(), Question, QuestionError, _report(), score() (+8 more)

### Community 26 - "Map of Germany"
Cohesion: 0.13
Nodes (22): Harita, Yeni görünüm ve Keşfet sayfası, GPA, Alman notu (Bavyera formülü), Harita ve tabelalar, Keşfet sayfası, Alman şehir tabelası renkleri, Tabelaların üst üste binmemesi, useEffect'in Promise döndürmesi (+14 more)

### Community 27 - "Ranking evaluation"
Cohesion: 0.14
Nodes (15): check(), load_profiles(), main(), programs_from_key(), _report(), Result, SampleProfile, test_every_degree_has_profiles_and_its_own_kind_of_key() (+7 more)

### Community 28 - "Downloader tests"
Cohesion: 0.19
Nodes (22): page(), redirect(), robots(), test_broken_answers_are_failures(), test_disallowed_page_is_never_requested(), test_endless_redirects_fail(), test_five_seconds_between_all_requests_and_robots_is_read_once(), test_longer_crawl_delay_is_respected() (+14 more)

### Community 29 - "Number and date checks"
Cohesion: 0.14
Nodes (13): unsupported(), has_number(), _claimed_numbers(), dates_in(), _missing_dates(), numbers_in(), years_in(), test_claim_that_the_source_supports() (+5 more)

### Community 30 - "Fetch tests"
Cohesion: 0.11
Nodes (10): Blocked, setup(), Setup, source(), test_blocked_page_uses_the_saved_file_and_its_own_date(), test_blocked_page_without_a_saved_file_asks_for_one(), test_failure_keeps_the_last_version_and_does_not_stop_the_others(), test_fetching_a_part_of_the_list_leaves_the_rest_alone() (+2 more)

### Community 31 - "Design decisions"
Cohesion: 0.11
Nodes (9): Kararlar, Alıntı kontrolü, app.approved, Cevap anahtarı, LangChain 1.x, Satır satır cevap denetimi, source_versions.content, Modele giden prompt (+1 more)

### Community 32 - "Extraction evaluation tests"
Cohesion: 0.15
Nodes (17): expected(), found(), score(), test_approved_optional_value_goes_when_its_sentence_is_gone(), test_approved_value_is_replaced_when_its_quote_is_gone(), test_comparison_counts_right_wrong_and_absent(), test_correction_replaces_the_value_and_is_approved(), test_corrections_and_rejected_values_do_not_count_as_extracted() (+9 more)

### Community 33 - "Migrations and example data"
Cohesion: 0.18
Nodes (16): _load(), migrate(), MigrationError, seed_examples(), current(), record(), test_changing_an_applied_migration_is_an_error(), test_failed_migration_leaves_nothing_behind() (+8 more)

### Community 34 - "Polite downloader"
Cohesion: 0.16
Nodes (7): Downloader, Failed, media_type_of(), open_client(), _redirect_target(), _site(), test_each_request_opens_its_own_connection()

### Community 35 - "Config catalog"
Cohesion: 0.17
Nodes (14): Catalog, City, DegreeSpec, Department, _departments(), FieldQuestion, FieldSpec, GradeSystem (+6 more)

### Community 36 - "Profile model and Bavarian grade"
Cohesion: 0.14
Nodes (12): bavarian_grade(), BachelorProfile, _Common, DoctorateProfile, Grade, MasterProfile, test_best_and_passing_grades_hit_the_ends_of_the_scale(), test_formula_matches_hand_calculation() (+4 more)

### Community 37 - "PDF text"
Cohesion: 0.13
Nodes (10): clean_cell(), table_to_markdown(), tidy(), _join_split_words(), _mark_headings(), _page_text(), _place(), _with_tables() (+2 more)

### Community 38 - "API tests"
Cohesion: 0.11
Nodes (5): rank(), test_every_stated_value_carries_quote_link_and_date(), test_example_programs_are_ranked_for_a_tau_student(), test_profile_is_neither_logged_nor_stored(), test_withdrawing_an_approval_removes_the_match()

### Community 39 - "Programme list page"
Cohesion: 0.18
Nodes (18): Check, ProgramResult, Status, CheckItem(), dateText(), DOT_ORDER, Dots(), GROUPS (+10 more)

### Community 40 - "Embedding model"
Cohesion: 0.12
Nodes (8): split_text(), by_length(), load_tokenizer(), _embedded_text(), count(), model_id(), test_e5_prefixes_are_applied(), test_no_embedded_text_exceeds_the_token_limit()

### Community 41 - "Text extraction command"
Cohesion: 0.15
Nodes (12): extract_all(), _extract_one(), Result, html(), setup(), Setup, test_almost_empty_page_is_a_failure_and_the_old_text_stays(), test_change_outside_the_text_is_no_change() (+4 more)

### Community 42 - "Universities in the search config"
Cohesion: 0.10
Nodes (21): city, names, names, wuerzburg-informatik, wuerzburg-ki, names, universities, FAU Erlangen-Nürnberg (+13 more)

### Community 43 - "PDF tests"
Cohesion: 0.24
Nodes (17): page_number(), pdf_to_text(), UnreadablePdf, make_pdf(), test_damaged_pdf_is_reported(), test_no_word_is_lost_when_tables_overlap(), test_pages_are_separated_and_can_be_found_again(), test_pdf_without_readable_text_is_reported() (+9 more)

### Community 44 - "Review API"
Cohesion: 0.16
Nodes (11): correct(), Correction, decide(), Decision, list_items(), ReviewItem, list_current_requirements(), list_programs() (+3 more)

### Community 45 - "Contradictions between sources"
Cohesion: 0.20
Nodes (13): differing_sentence(), _levels(), _months(), _sentences(), _states(), _states_another(), differs(), test_heading_says_what_a_date_is_about() (+5 more)

### Community 46 - "Notation of values"
Cohesion: 0.25
Nodes (15): _availability(), _certificate(), _choice(), _dates(), _decimal(), _early_application(), _ects(), _grade() (+7 more)

### Community 47 - "Extraction run"
Cohesion: 0.15
Nodes (9): extract_all(), extract_program(), _keeps_current(), get_current_requirement(), list_program_texts(), set_review_status(), _seed_file(), test_optional_field_is_hidden_once_its_absence_is_approved() (+1 more)

### Community 48 - "HTML text"
Cohesion: 0.15
Nodes (9): _level(), _page_data_html(), _read_rows(), _sections(), _span(), _table_rows(), _to_markdown(), _without_known_sections() (+1 more)

### Community 49 - "HTML text tests"
Cohesion: 0.30
Nodes (16): html_to_text(), next_page(), node(), page(), test_collapsed_sections_are_included(), test_damaged_page_data_is_ignored(), test_encoding_declared_in_the_page_is_used(), test_headings_lists_and_paragraphs_keep_their_structure() (+8 more)

### Community 50 - "Docker Compose"
Cohesion: 0.11
Nodes (17): environment, healthcheck, image, ports, volumes, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER (+9 more)

### Community 51 - "Value parsing tests"
Cohesion: 0.26
Nodes (11): NotationError, parse(), parse_value(), test_short_form_becomes_a_value(), test_unreadable_text_is_an_error_and_never_a_guess(), test_fixed_date_must_name_its_intake(), test_old_toefl_score_does_not_fit_the_new_scale(), test_overlapping_audiences_are_invalid() (+3 more)

### Community 52 - "Extraction prompt"
Cohesion: 0.18
Nodes (8): _origin(), prompt_input(), Result, source_block(), without_tags(), test_condition_instead_of_a_number_is_asked_for_as_ambiguous(), test_failed_program_does_not_stop_the_others_and_is_listed_at_the_end(), extract_program()

### Community 53 - "Search dictionary"
Cohesion: 0.13
Nodes (15): applicant, foreign, ignore, ignore_if_foreign, overview, fields, words, subjects (+7 more)

### Community 54 - "Approved facts for answers"
Cohesion: 0.23
Nodes (8): _alternatives(), approved_facts(), _document(), find_conflicts(), _is_usable(), _label(), _value(), Çelişki

### Community 55 - "Extraction test setup"
Cohesion: 0.14
Nodes (5): setup(), test_examples_are_hidden_as_soon_as_there_is_a_real_program(), FakeModel, setup(), Setup

### Community 56 - "Language API tests"
Cohesion: 0.19
Nodes (8): api(), rank(), test_catalog(), test_errors_of_the_review_page(), test_note_of_a_program(), note(), test_one_request_does_not_change_the_language_of_the_next(), test_rank()

### Community 57 - "Extraction evaluation"
Cohesion: 0.23
Nodes (10): _comparable(), compare(), _describe_expected(), _describe_row(), FieldScore, _is_correct(), _normalized(), _report() (+2 more)

### Community 58 - "RAG skeleton"
Cohesion: 0.15
Nodes (10): chunks, RAG iskeleti (/ask), BaseRetriever, ChatPromptTemplate, Cosine distance, Embedding, HuggingFaceEmbeddings, init_chat_model (+2 more)

### Community 59 - "Cited answers"
Cohesion: 0.15
Nodes (8): Structured output (JSON Schema), B7: Kaynaklı cevaplar, "Bunu kayıtlı kaynaklarda bulamadım", Kaynaklı cevap akışı, Üç dilde cevap, Faithfulness, Cevabı varken "bulamadım", Açık: yazıyla geçen Türkçe sayılar

### Community 60 - "Rank API"
Cohesion: 0.28
Nodes (7): rank_programs(), RankRequest, RankResponse, testdaf_what_if(), WhatIfRequest, WhatIfResponse, TestDaF denemesi

### Community 61 - "Answer key and measurements"
Cohesion: 0.19
Nodes (9): B3 ve B4: Cevap anahtarı ve şart çıkarma, Cevap anahtarı, İlk çıkarma ölçümü: 70 şartın 51'i aynı, origin sütunu (llm, manual, example), "Belirsiz" durumu, Gerçek programlarla kontrol, Onaylı değerler uygulamaya nasıl giriyor, Onaylı değerleri dosyadan yükleme (+1 more)

### Community 62 - "Quote check"
Cohesion: 0.32
Nodes (8): normalize(), quote_in_source(), test_anything_else_is_rejected(), test_hyphen_between_digits_is_never_dropped(), test_layout_differences_are_ignored(), test_quote_may_end_with_the_full_stop_of_a_date(), test_quote_must_not_end_inside_a_number(), test_sentence_number_of_a_regulation_may_stand_right_before_the_quote()

### Community 63 - "README and project overview"
Cohesion: 0.17
Nodes (9): _FakeModel, gemini-3.8-flash, Üç dil, FakeListChatModel, README, Bu sürümde olmayanlar, Gemini kullanmak, uniweg (+1 more)

### Community 64 - "Search fields config"
Cohesion: 0.17
Nodes (12): fields, application_deadline, application_start, availability, early_application, english, german, min_grade (+4 more)

### Community 65 - "Source download notes"
Cohesion: 0.22
Nodes (10): Frankfurt yönetmeliği, schema_migrations, B1: Kaynak indirme, Elle kaydetme, httpx.MockTransport, Kaynak indirme, Protego, robots.txt (+2 more)

### Community 66 - "Extraction flow and human approval"
Cohesion: 0.22
Nodes (5): Şart çıkarma akışı, Cümleye yapışık cümle numarası, Üstü çizili kurallar, "1.500" binlik nokta, Sayının ortasında biten alıntı

### Community 67 - "Evidence tests"
Cohesion: 0.31
Nodes (5): missing_from_quote(), missing(), test_numbers_in_a_free_text_summary_must_be_in_the_quote(), test_value_that_is_in_the_quote(), test_value_that_is_not_in_the_quote()

### Community 68 - "Intakes"
Cohesion: 0.27
Nodes (3): resolve(), test_date_belongs_to_an_intake(), test_impossible_date_is_an_error()

### Community 69 - "Text extraction notes"
Cohesion: 0.20
Nodes (9): _changed_lines(), TU Darmstadt yönetmeliği, B2: Metin çıkarma, BeautifulSoup, Değişen satırlar, markdownify, Metin çıkarma, pdfplumber (+1 more)

### Community 70 - "Source list"
Cohesion: 0.36
Nodes (7): load_sources(), load(), test_conflicting_rows_are_refused(), test_invalid_row_is_refused(), test_row_is_read(), test_the_real_list_is_valid_and_covers_every_degree(), test_university_wide_row_belongs_to_no_program()

### Community 71 - "Data model"
Cohesion: 0.24
Nodes (9): superseded_at, Veri modeli ve SQL katmanı, programs, requirements, source_versions, sources, SQL injection, SQLAlchemy + Alembic (+1 more)

### Community 72 - "Quota message tests"
Cohesion: 0.28
Nodes (4): ProviderRateLimitError, test_errors_are_explained_in_the_language_of_the_request(), test_used_up_quotas_and_a_busy_model_are_told_apart(), fail()

### Community 73 - "New programs"
Cohesion: 0.22
Nodes (9): names, names, OTH Regensburg, TH Rosenheim, B9: Yeni üniversite ve yeni derece eklemek, OTH Regensburg, Informatik (Master), Saarbrücken Graduate School of Computer Science (Doktora), TH Rosenheim, Informatik (Master) (+1 more)

### Community 74 - "Ranking engine notes"
Cohesion: 0.33
Nodes (4): GPA, Sıralama motoru (01), Not formülü, Sıralama motoru

### Community 75 - "tests/conftest.py"
Cohesion: 0.29
Nodes (3): _is_this_computer(), no_internet(), guarded()

### Community 76 - "Home university config"
Cohesion: 0.25
Nodes (7): grade_system, id, name, short_name, sources, total_ects, TAÜ bölümleri

### Community 77 - "parametrize"
Cohesion: 0.29
Nodes (5): test_answer_without_a_valid_source_is_not_shown(), test_correction_without_proof_is_refused(), test_review_is_refused_for_foreign_origin_or_forwarded_address(), test_review_is_refused_from_elsewhere(), test_review_says_whether_the_source_is_silent()

### Community 79 - "Question history notes"
Cohesion: 0.33
Nodes (3): Soru geçmişi, Soru geçmişi ve bekleme, loadProfile()

### Community 84 - "extraction.yaml"
Cohesion: 0.50
Nodes (3): admission_limit, ask, sources

### Community 85 - "extra_exam"
Cohesion: 0.50
Nodes (4): extra_exam, ask, sources, Ek sınav

### Community 86 - "application_deadline"
Cohesion: 0.67
Nodes (3): application_deadline, ask, sources

### Community 87 - "application_route"
Cohesion: 0.67
Nodes (3): application_route, ask, sources

### Community 88 - "application_start"
Cohesion: 0.67
Nodes (3): application_start, ask, sources

### Community 89 - "availability"
Cohesion: 0.67
Nodes (3): availability, ask, sources

### Community 90 - "early_application"
Cohesion: 0.67
Nodes (3): early_application, ask, sources

### Community 91 - "english"
Cohesion: 0.67
Nodes (3): english, ask, sources

### Community 92 - "entrance_exam"
Cohesion: 0.67
Nodes (3): entrance_exam, ask, sources

### Community 93 - "funding"
Cohesion: 0.67
Nodes (3): funding, ask, sources

### Community 94 - "german"
Cohesion: 0.67
Nodes (3): german, ask, sources

### Community 95 - "min_grade"
Cohesion: 0.67
Nodes (3): min_grade, ask, sources

### Community 96 - "research_proposal"
Cohesion: 0.67
Nodes (3): research_proposal, ask, sources

### Community 97 - "school_diploma"
Cohesion: 0.67
Nodes (3): school_diploma, ask, sources

### Community 98 - "subject_ects"
Cohesion: 0.67
Nodes (3): subject_ects, ask, sources

### Community 99 - "supervisor"
Cohesion: 0.67
Nodes (3): supervisor, ask, sources

### Community 100 - "total_ects"
Cohesion: 0.67
Nodes (3): total_ects, ask, sources

### Community 101 - "tuition_non_eu"
Cohesion: 0.67
Nodes (3): tuition_non_eu, ask, sources

### Community 102 - "uni_assist"
Cohesion: 0.67
Nodes (3): uni_assist, ask, sources

## Knowledge Gaps
- **12 isolated node(s):** `uniweg-backend`, `Bu sürümde olmayanlar`, `SQLAlchemy + Alembic`, `ChatPromptTemplate`, `StrOutputParser` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 568 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Kararlar` connect `Design decisions` to `Answer evaluation`, `Understanding a question`, `Explore page and sliders`, `Extraction schema`, `Chat model and quota`, `Degrees and fields config`, `FastAPI app setup`, `Search design and Hit@5`, `Map of Germany`, `Migrations and example data`, `PDF text`, `Text extraction command`, `Universities in the search config`, `Extraction run`, `HTML text`, `Docker Compose`, `Search dictionary`, `Approved facts for answers`, `RAG skeleton`, `Rank API`, `README and project overview`, `Source download notes`, `Text extraction notes`, `Data model`, `Ranking engine notes`, `Home university config`, `Question history notes`, `get_today()`, `extra_exam`?**
  _High betweenness centrality (0.121) - this node is a cross-community bridge._
- **What connects `uniweg-backend`, `Bu sürümde olmayanlar`, `SQLAlchemy + Alembic` to the rest of the system?**
  _12 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Ranking rule tests` be split into smaller, more focused modules?**
  _Cohesion score 0.07575757575757576 - nodes in this community are weakly interconnected._
- **Why does `Üç dil` connect `README and project overview` to `Ranking rule tests`, `Ranking rules and backend languages`, `Interface languages`, `Design decisions`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Should `Ranking rules and backend languages` be split into smaller, more focused modules?**
  _Cohesion score 0.05956112852664577 - nodes in this community are weakly interconnected._
- **Why does `Veriyle genişleme` connect `Search design and Hit@5` to `New programs`, `Search dictionary`, `extraction.yaml`, `Fetching sources`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Should `Answer evaluation` be split into smaller, more focused modules?**
  _Cohesion score 0.06233538191395961 - nodes in this community are weakly interconnected._