async function uploadPDF() {

    const fileInput =
        document.getElementById(
            "pdfFile"
        );

    const file =
        fileInput.files[0];

    if (!file) {

        alert(
            "Please select a PDF."
        );

        return;
    }

    const loading =
        document.getElementById(
            "loading"
        );

    loading.style.display =
        "block";

    const formData =
        new FormData();

    formData.append(
        "file",
        file
    );

    try {

        const response =
            await fetch(
                "/summarize",
                {
                    method: "POST",
                    body: formData
                }
            );

        const data =
            await response.json();

        document.getElementById(
            "summary"
        ).innerText =
            data.summary;

    } catch (error) {

        console.error(error);

        alert(
            "Error generating summary."
        );
    }

    loading.style.display =
        "none";
}