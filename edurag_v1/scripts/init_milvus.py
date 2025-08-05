# scripts/init_milvus.py
import sys, os
from typing import List, Dict, Any
from pymilvus import connections, utility, Collection, CollectionSchema, FieldSchema, DataType
import markdown
from bs4 import BeautifulSoup
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ..base import conf, logger
except ImportError:
    # 当直接运行时使用绝对导入
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)

    from edurag_v1.base import conf, logger

import dashscope
from dashscope import TextEmbedding
dashscope.api_key = conf.DASHSCOPE_API_KEY  # 设置 API key

def connect_to_milvus():
    """
    连接 Milvus 服务。
    """
    try:
        if not connections.has_connection("default"):
            connections.connect(
                alias="default",
                host=conf.MILVUS_HOST,
                port=conf.MILVUS_PORT,
                db_name=conf.MILVUS_DATABASE_NAME
            )
        logger.info("Milvus 连接成功。")
    except Exception as e:
        logger.error(f"Milvus 连接失败: {e}")
        raise


def create_milvus_collection():
    """
    创建 Milvus 集合（如果不存在）。
    """
    if utility.has_collection(conf.MILVUS_COLLECTION_NAME):
        utility.drop_collection(conf.MILVUS_COLLECTION_NAME)
        logger.warning(f"已删除旧的集合 '{conf.MILVUS_COLLECTION_NAME}'。")

    # 字段定义
    fields = [
        FieldSchema(name="pk", dtype=DataType.VARCHAR, is_primary=True, auto_id=False, max_length=100),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1536),
        FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=65535),
        FieldSchema(name="source", dtype=DataType.VARCHAR, max_length=255)
    ]

    # 集合 Schema
    schema = CollectionSchema(fields, description="EduRAG System documents")

    # 创建集合
    collection = Collection(
        name=conf.MILVUS_COLLECTION_NAME,
        schema=schema,
        using="default"
    )
    logger.info(f"集合 '{conf.MILVUS_COLLECTION_NAME}' 创建成功。")
    return collection


def create_index(collection: Collection):
    """
    为向量字段创建索引。
    """
    index_params = {
        "index_type": "IVF_FLAT",
        "metric_type": "L2",
        "params": {"nlist": 128}
    }
    collection.create_index(field_name="embedding", index_params=index_params)
    logger.info("索引创建成功。")


def get_text_chunks_from_markdown(file_path: str, source: str) -> List[Dict[str, str]]:
    """
    读取 Markdown 文件，进行分块处理。
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            markdown_text = f.read()

        # 将 Markdown 转换为 HTML，然后提取纯文本
        html = markdown.markdown(markdown_text)
        soup = BeautifulSoup(html, features="html.parser")
        text = soup.get_text()

        # 使用 Langchain 的文本分割器进行分块
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=conf.CHILD_CHUNK_SIZE,
            chunk_overlap=conf.CHUNK_OVERLAP,
            length_function=len
        )
        chunks = text_splitter.split_text(text)

        logger.info(f"文件 '{file_path}' 分割为 {len(chunks)} 个块。")

        return [{"content": chunk, "source": source} for chunk in chunks]
    except Exception as e:
        logger.error(f"处理文件 '{file_path}' 失败: {e}")
        return []


def get_embeddings_for_chunks(chunks: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """
    调用 DashScope API 为文档块生成向量嵌入。
    """
    contents = [chunk['content'] for chunk in chunks]
    try:
        resp = TextEmbedding.call(model="text-embedding-v2", input=contents)
        if resp.status_code == 200:
            # 检查响应格式
            if isinstance(resp.output, dict) and 'embeddings' in resp.output:
                embeddings = [emb['embedding'] for emb in resp.output['embeddings']]
                # 组合向量和元数据
                for i, chunk in enumerate(chunks):
                    chunk['embedding'] = embeddings[i]
                    chunk['pk'] = str(hash(chunk['content']))  # 使用哈希作为唯一主键
                logger.info(f"成功为 {len(chunks)} 个块生成嵌入。")
                return chunks
            else:
                raise ValueError(f"响应格式不正确: {resp.output}")
        else:
            raise ValueError(f"嵌入生成失败: {resp}")
    except Exception as e:
        logger.error(f"批量生成嵌入失败: {e}")
        return []


def insert_data_to_milvus(collection: Collection, data: List[Dict[str, Any]]):
    """
    将处理好的数据批量插入 Milvus。
    """
    if not data:
        return

    try:
        collection.insert(data)
        collection.flush()
        logger.info(f"成功插入 {len(data)} 条数据到 Milvus。")
    except Exception as e:
        logger.error(f"数据插入 Milvus 失败: {e}")
        raise


def main():
    """
    Milvus 初始化主程序。
    """
    try:
        # 1. 连接 Milvus 服务
        connect_to_milvus()

        # 2. 创建集合和索引
        collection = create_milvus_collection()
        create_index(collection)

        # 3. 准备数据并插入
        documents_dir = "data/documents"
        # 假设 data/documents 目录下有 python.md, java.md, go.md 等文件
        file_paths = [os.path.join(documents_dir, f) for f in os.listdir(documents_dir) if f.endswith('.md')]

        all_chunks = []
        for file_path in file_paths:
            source = os.path.basename(file_path).split('.')[0]
            chunks = get_text_chunks_from_markdown(file_path, source)
            all_chunks.extend(chunks)

        if not all_chunks:
            logger.warning("未找到文档或文档内容为空，无法插入数据。")
            return

        # 4. 生成嵌入并插入 Milvus
        processed_data = get_embeddings_for_chunks(all_chunks)
        insert_data_to_milvus(collection, processed_data)

        # 5. 加载集合到内存
        collection.load()
        logger.info("集合已加载到内存，可以开始搜索。")

    except Exception as e:
        logger.error(f"Milvus 初始化程序执行失败: {e}")
    finally:
        if connections.has_connection("default"):
            connections.disconnect("default")
            logger.info("Milvus 连接已断开。")


if __name__ == '__main__':
    # 确保 data/documents 目录存在，并且其中有 .md 文件
    os.makedirs("data/documents", exist_ok=True)
    with open("data/documents/python.md", "w", encoding="utf-8") as f:
        f.write(
            "# Python 基础\n\nPython的GIL是什么？\n\nPython中的GIL（全局解释器锁）是...它确保同一时刻只有一个线程在执行Python字节码。\n\n如何定义一个函数？\n\n使用`def`关键字...\n")
    with open("data/documents/java.md", "w", encoding="utf-8") as f:
        f.write("# Java 并发\n\n如何在Java中创建线程？\n\n可以通过两种方式：继承Thread类或实现Runnable接口...\n")

    main()