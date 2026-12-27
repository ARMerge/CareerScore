/**
 * Único texto de privacidade do app, lido pelo diálogo da landing e pelo card da análise.
 * Cada frase descreve o que o código faz hoje; se o envio de dados mudar, este texto muda junto.
 */
export const textoPrivacidade: readonly { titulo: string; texto: string }[] = [
  {
    titulo: 'Sem conta',
    texto:
      'O que você preenche, seu histórico de notas e o que você marca ou edita no relatório ficam salvos neste navegador. Os arquivos de currículo e de certificados são lidos aqui mesmo: não são enviados nem salvos. Para apagar o que ficou salvo, limpe os dados deste site no navegador.',
  },
  {
    titulo: 'Busca de vagas',
    texto:
      'Para buscar vagas, o site envia ao nosso servidor, quando houver: a área, um cargo (o que você busca ou um da sua experiência), o tipo de vaga (como estágio), cidade, estado e, se você escolher uma só, a modalidade. Quem marca que está explorando caminhos envia termos genéricos no lugar do cargo. O servidor consulta o serviço JSearch (OpenWeb Ninja) sem cidade e estado, e registra o texto da busca.',
  },
  {
    titulo: 'GitHub',
    texto:
      'Se você informar um link do GitHub, seu navegador consulta os dados públicos desse usuário direto no GitHub.',
  },
  {
    titulo: 'Outros serviços',
    texto: 'As fontes do site são carregadas do Google Fonts, e os links externos que você abrir levam a outros sites.',
  },
]

/** Versão curta, para o card da análise; o detalhe fica no diálogo. */
export const resumoPrivacidade =
  'Seu perfil fica salvo neste navegador. A busca de vagas envia parte dos dados a serviços externos, e o GitHub é consultado se você informar o link.'
