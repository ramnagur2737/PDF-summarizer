import re


MODEL_NAME = "sshleifer/distilbart-cnn-12-6"

tokenizer = None
model = None


def get_model():
    from transformers import AutoModelForSeq2SeqLM
    from transformers import AutoTokenizer

    global tokenizer
    global model

    if tokenizer is None or model is None:
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)

    return tokenizer, model


def remove_repeated_sentences(text):
    sentences = re.split(
        r"(?<=[.!?])\s+",
        text.strip()
    )

    seen = set()
    unique_sentences = []

    for sentence in sentences:
        normalized = re.sub(
            r"\s+",
            " ",
            sentence.lower().strip()
        )

        if normalized and normalized not in seen:
            seen.add(normalized)
            unique_sentences.append(sentence.strip())

    return " ".join(unique_sentences)


def summarize_text(text):
    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    if not text:
        return "No readable text was found in this PDF."

    word_count = len(text.split())

    if word_count < 80:
        return text

    max_length = 180
    min_length = 45 if word_count > 160 else 20

    current_tokenizer, current_model = get_model()

    inputs = current_tokenizer(
        text,
        return_tensors="pt",
        max_length=1024,
        truncation=True
    )

    outputs = current_model.generate(
        inputs.input_ids,
        attention_mask=inputs.attention_mask,
        max_length=max_length,
        min_length=min_length,
        num_beams=4,
        do_sample=False,
        no_repeat_ngram_size=3,
        repetition_penalty=1.2,
        early_stopping=True
    )

    summary = current_tokenizer.decode(
        outputs[0],
        skip_special_tokens=True
    )

    return remove_repeated_sentences(
        summary
    )


def summarize_chunks(chunks):
    summaries = [
        summarize_text(chunk)
        for chunk in chunks
        if chunk.strip()
    ]

    if not summaries:
        return "No readable text was found in this PDF."

    combined_summary = " ".join(summaries)

    if len(combined_summary.split()) <= 220:
        return remove_repeated_sentences(combined_summary)

    return summarize_text(combined_summary)

