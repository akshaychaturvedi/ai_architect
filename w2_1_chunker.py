import time
from pathlib import Path
from typing import Literal

from litellm import completion
from pydantic import BaseModel, Field


class DataChunk(BaseModel):
    chunk_id: int
    source: str
    section_title: str
    char_count: int
    text: str


class Chunker:
    def __init__(self, filename):
        self.filename = filename
        self.max_chunk_length = 450
        self.chunk_overlap = 80
        self.step = self.max_chunk_length - self.chunk_overlap

    def read_file_content(self):
        file = Path(self.filename)
        if file.exists():
            self.content = file.read_text()
            return self.content

    def chunker(self, content, current_chunk_id, section_title, chunks):
        content_length = len(content)
        chunk_id = current_chunk_id

        if content_length > self.max_chunk_length:
            for i in range(0, content_length, self.step):
                chunk_id += 1
                text = content[i:i+self.max_chunk_length]
                chunk = DataChunk(
                    chunk_id=chunk_id,
                    source=self.filename,
                    section_title=section_title,
                    char_count=len(text),
                    text=text
                )
                chunks.append(chunk)
        else:
            chunk = DataChunk(
                            chunk_id=current_chunk_id + 1,
                            source=self.filename,
                            section_title=section_title,
                            char_count=len(content),
                            text=content
                        )
            chunks.append(chunk)
            chunk_id += 1
        return chunk_id
            

    def chunk_content(self):

        self.read_file_content()

        data = self.content.split(sep="##")[1:]

        chunks: list[DataChunk] = []

        chunk_id = 0

        for i in range(len(data)):
            section_title, _, content = data[i].partition("\n")
            chunk_id = self.chunker(
                content=content,
                current_chunk_id=chunk_id,
                section_title=section_title,
                chunks=chunks,
            )

        return chunks


if __name__ == "__main__":
    filepath = "./sap_btp_rag_guide.md"
    my_chunker = Chunker(filepath)
    print(my_chunker.chunk_content())
