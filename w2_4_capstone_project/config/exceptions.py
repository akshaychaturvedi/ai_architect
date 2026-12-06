class IngestionPipelineError(Exception):
    pass

class FilePathError(IngestionPipelineError):
    pass    

class EmptyFolderError(IngestionPipelineError):
    pass

class FileReadError(IngestionPipelineError):
    pass