FROM apache/spark:4.1.4-scala2.13-java17-ubuntu
ARG ICEBERG=1.12.0
ADD --chown=spark:spark https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-spark-runtime-4.1_2.13/${ICEBERG}/iceberg-spark-runtime-4.1_2.13-${ICEBERG}.jar /opt/spark/jars/
COPY spark-defaults.conf log4j2.properties /opt/spark/conf/
ENV PATH=/opt/spark/bin:$PATH
