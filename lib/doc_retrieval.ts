/**
 * Client for the EDITH Doc Engine Python backend.
 * Endpoint: POST /api/v1/doc/run
 */

export interface DocQueryResponse {
    answers: string[];
}

export async function queryDocService(
    docUrl: string,
    questions: string[],
    serviceUrl: string,
    token: string,
): Promise<DocQueryResponse> {
    const url = `${serviceUrl.replace(/\/$/, '')}/api/v1/doc/run`;

    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
            documents: docUrl,
            questions,
        }),
    });

    if (!response.ok) {
        const errText = await response.text().catch(() => 'Unknown error');
        throw new Error(`Doc service error ${response.status}: ${errText}`);
    }

    const data = await response.json() as DocQueryResponse;
    return data;
}

/**
 * Upload a local file and answer questions via the doc engine.
 * Uses multipart/form-data — called directly from the sidepanel (no background needed).
 */
export async function uploadDocAndQuery(
    file: File,
    questions: string[],
    serviceUrl: string,
): Promise<DocQueryResponse> {
    const url = `${serviceUrl.replace(/\/$/, '')}/api/v1/doc/upload`;

    const formData = new FormData();
    formData.append('file', file, file.name);
    formData.append('questions', JSON.stringify(questions));

    const response = await fetch(url, {
        method: 'POST',
        body: formData,
        // Note: do NOT set Content-Type header — browser sets it automatically with boundary
    });

    if (!response.ok) {
        const errText = await response.text().catch(() => 'Unknown error');
        throw new Error(`Doc upload error ${response.status}: ${errText}`);
    }

    return await response.json() as DocQueryResponse;
}

