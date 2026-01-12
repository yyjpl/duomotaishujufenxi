import uvicorn


if __name__ == '__main__':
    # Run the FastAPI app in multimodal_analysis.multimodal_api:app
    uvicorn.run('multimodal_analysis.multimodal_api:app', host='127.0.0.1', port=8000, reload=True)
