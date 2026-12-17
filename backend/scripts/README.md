# Scripts de maintenance — PFA DocIntelligence ENIAD

## fix_dataset.py
Normalise les labels de classified.jsonl et génère
des documents synthétiques pour les classes manquantes.
Usage: cd backend && python scripts/fix_dataset.py

## generate_pdfs.py
Génère 300 PDFs synthétiques par type de document manquant.
Usage: cd backend && python scripts/generate_pdfs.py

## reindex_chroma.py
Réindexe tous les documents de pfa.db dans ChromaDB.
À lancer après avoir copié pfa.db sur une nouvelle machine.
Usage: cd backend && python scripts/reindex_chroma.py

## index_dataset.py
Vectorise classified.jsonl dans ChromaDB collection "documents".
Usage: cd backend && python scripts/index_dataset.py

## run_pipeline.py
Lance le pipeline batch OCR + classification sur les PDFs générés.
Usage: cd backend && python scripts/run_pipeline.py

## stage1_scraper.py
Scrape des sites marocains pour collecter des documents réels.
Usage: cd backend && python scripts/stage1_scraper.py

## stage2_generator.py
Génère des documents synthétiques pour le dataset d'entraînement.
Usage: cd backend && python scripts/stage2_generator.py

## index_rag_corpus.py
Indexe classified.jsonl dans rag_chunks_e5 ChromaDB collection.
Usage: cd backend && python scripts/index_rag_corpus.py

## add_document.py
Ajoute manuellement un document dans ChromaDB RAG collection.
Usage: cd backend && python scripts/add_document.py
