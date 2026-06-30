# Dissertação sobre o Data Lake Biomédico: Arquitetura em Camadas, Proveniência e Integração na Plataforma de Bioinformática

## 1. Introdução

A pesquisa biomédica computacional enfrenta um desafio estrutural de gerenciamento de dados que transcende as capacidades de bancos de dados relacionais convencionais. Entre a coleta de dados brutos e o processamento analítico, observa-se uma lacuna arquitetural: a ausência de uma camada de armazenamento organizada, governada e acessível que atenda às demandas específicas de arquivos biológicos de grande volume, formatos heterogêneos e requisitos rigorosos de rastreabilidade. Esta dissertação apresenta o Data Lake Biomédico como solução para essa lacuna, descrevendo sua arquitetura em camadas progressivas, seu sistema de proveniência e seu papel como núcleo integrador da plataforma.

## 2. Fundamentação: A Insuficiência dos Bancos de Dados Tradicionais

Bancos de dados relacionais impõem esquemas rígidos que se adequam mal a dados biomédicos brutos, os quais frequentemente assumem a forma de arquivos binários de grande volume — FASTQ, BAM, VCF, mzML — sem representação natural em linhas e colunas. Ademais, o modelo relacional oferece suporte limitado a versionamento de objetos, políticas de retenção diferenciadas por estágio de maturidade e rastreamento de linhagem entre transformações sucessivas. Essas limitações motivam a adoção de uma arquitetura de data lake, na qual o armazenamento de objetos (MinIO) e o banco de metadados (PostgreSQL) operam de forma complementar, cada qual especializado em sua função.

## 3. Arquitetura em Camadas Progressivas

O Data Lake adota uma arquitetura de quatro camadas — raw, processed, curated e archive — cada qual com propósito, política de retenção e nível de governança específicos.

A camada raw constitui o domínio da imutabilidade. Uma vez depositado, o dado bruto não pode ser alterado ou excluído, garantindo que toda descoberta subsequente possa ser rastreada até sua origem com fidelidade integral. Essa imutabilidade é implementada por meio de object-lock no MinIO em modo GOVERNANCE, que impede alterações por período configurável.

A camada processed armazena resultados de pipelines computacionais — alinhamentos genômicos, matrizes de expressão transcriptômica, quantificações proteômicas —, representando o primeiro nível de transformação dos dados brutos em informação analisável.

A camada curated abriga datasets revisados manualmente, anotados semanticamente e validados quanto à qualidade, constituindo o repositório de dados prontos para consumo por ferramentas de aprendizado de máquina, inferência estatística e biologia de sistemas.

A camada archive funciona como repositório de longa retenção para backups e dados cuja frequência de acesso justifica armazenamento de menor custo, com políticas de ciclo de vida que expiram objetos automaticamente após períodos determinados.

## 4. Proveniência e Reprodutibilidade

O sistema de proveniência do Data Lake atribui a cada dataset um registro de linhagem que documenta sua origem, todas as transformações sofridas e as referências aos datasets antecessores. Esse registro, armazenado no PostgreSQL e acessível via API REST, constitui a garantia de que um pesquisador pode reproduzir integralmente o fluxo de processamento que levou a um resultado publicado, mesmo anos após a execução original. A proveniência é, nesse sentido, a materialização técnica do princípio de reprodutibilidade científica no contexto da plataforma.

## 5. Integração na Arquitetura da Plataforma

O Data Lake ocupa posição central na topologia da plataforma, funcionando como ponto de convergência e redistribuição de dados. Os coletores do Projeto 1 depositam dados brutos na camada raw; os pipelines de processamento dos Projetos 3, 4 e 5 leem dessas camadas e escrevem resultados nas camadas processed e curated; os módulos de biologia de sistemas (Projetos 6 a 8) e inteligência artificial (Projeto 14) consomem dados das camadas curated e archive. Essa arquitetura evita a fragmentação dos dados entre módulos independentes e estabelece um repositório único e consistente para toda a plataforma.

## 6. Interface de Navegação

Um frontend construído em TypeScript com Plotly oferece visualização interativa do catálogo, exame de metadados, navegação pela árvore de proveniência e acompanhamento do status de backups. Essa interface torna tangível o fluxo de dados através da plataforma — da coleta à descoberta —, permitindo que pesquisadores explorem visualmente o acervo sem necessidade de consultas diretas à API.

## 7. Considerações Finais

O Data Lake Biomédico não constitui um mero repositório passivo, mas sim a espinha dorsal da Plataforma Integrada de Bioinformática — o sistema que transporta dados entre os módulos de pesquisa. Sua arquitetura em camadas progressivas, seu sistema de proveniência e sua integração bidirecional com coletores e pipelines estabelecem as condições necessárias para que a plataforma opere de forma coesa, rastreável e escalável.
