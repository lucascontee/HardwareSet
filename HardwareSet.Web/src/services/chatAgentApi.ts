import type {
  BuildSelection,
  CompatibilityReport,
  HardwareProduct,
} from '../types/hardware';
import { SLOT_DEFINITIONS, formatBRL } from '../data/hardwareCatalog';

const rawChatAgentUrl =
  import.meta.env.VITE_CHAT_AGENT_URL || 'http://localhost:8000';

export const CHAT_AGENT_BASE_URL = rawChatAgentUrl.replace(/\/+$/, '');

interface ChatAgentResponse {
  answer?: string;
  error?: string;
}

const CONNECTION_ERROR_MESSAGE =
  'Não foi possível conectar ao assistente no momento. Verifique se o serviço de chat está em execução.';

export async function sendMessageToChatAgent(
  question: string,
  signal?: AbortSignal
): Promise<string> {
  let response: Response;

  try {
    response = await fetch(`${CHAT_AGENT_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify({ question }),
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err;
    }
    throw new Error(CONNECTION_ERROR_MESSAGE);
  }

  let data: ChatAgentResponse | null = null;
  try {
    data = (await response.json()) as ChatAgentResponse;
  } catch {
    data = null;
  }

  if (!response.ok) {
    throw new Error(
      data?.error ||
        'Não foi possível obter resposta do assistente no momento.'
    );
  }

  if (!data?.answer || typeof data.answer !== 'string') {
    throw new Error(
      'O assistente retornou uma resposta vazia. Tente novamente.'
    );
  }

  return data.answer.trim();
}

export function formatBuildForAssistant(
  selection: BuildSelection,
  compatibility: CompatibilityReport | null
): { displayMessage: string; prompt: string } {
  const selectedParts: HardwareProduct[] = [];
  const displayLines: string[] = [];
  const promptLines: string[] = [];

  for (const slot of SLOT_DEFINITIONS) {
    const product = selection[slot.category];
    if (product) {
      selectedParts.push(product);
      const formattedPrice = formatBRL(product.price);
      displayLines.push(`- ${slot.shortLabel}: ${product.name} (${formattedPrice})`);

      const mainSpecs = product.specs
        .slice(0, 4)
        .map((spec) => `${spec.label}: ${spec.value}`)
        .join(' | ');
      const specSuffix = mainSpecs ? ` — ${mainSpecs}` : '';
      promptLines.push(
        `- ${slot.label}: ${product.name} (${formattedPrice})${specSuffix}`
      );
    } else {
      displayLines.push(`- ${slot.shortLabel}: Não selecionado`);
      promptLines.push(`- ${slot.label}: Vazio (ainda não selecionado)`);
    }
  }

  const totalPrice = selectedParts.reduce((sum, item) => sum + item.price, 0);
  const fallbackWattage = selectedParts.reduce(
    (sum, item) => sum + item.wattage,
    0
  );
  const estimatedWatts =
    compatibility && selectedParts.length > 0
      ? compatibility.estimatedTdpWatts
      : fallbackWattage;

  const psuPart = selection.psu;
  const psuSummary = compatibility?.providedPsuWatts
    ? `${compatibility.providedPsuWatts}W informados`
    : psuPart
    ? psuPart.name
    : 'Fonte ainda não selecionada';

  const hardwareIssues = (compatibility?.issues || []).filter(
    (issue) => issue.code !== 'INCOMPLETE_BUILD'
  );

  const issuesSection =
    hardwareIssues.length > 0
      ? `\nAlertas atuais de compatibilidade:\n${hardwareIssues
          .map((issue) => `- [${issue.severity}] ${issue.title}: ${issue.description}`)
          .join('\n')}`
      : '\nCompatibilidade preliminar: sem conflitos graves detectados até o momento.';

  const displayMessage = [
    'Analise as configurações do PC que estou montando e sugira melhorias:',
    ...displayLines,
    `Valor total até agora: ${formatBRL(totalPrice)}`,
  ].join('\n');

  const prompt = [
    'Estou montando este computador na HardwareSet e gostaria de um feedback completo, estimativa de FPS médio em jogos e possíveis pontos de melhoria:',
    ...promptLines,
    '',
    `Resumo do setup:`,
    `- Peças preenchidas: ${selectedParts.length} de ${SLOT_DEFINITIONS.length}`,
    `- Valor total atual: ${formatBRL(totalPrice)}`,
    `- Consumo energético estimado: ${estimatedWatts}W`,
    `- Fonte selecionada: ${psuSummary}`,
    issuesSection,
    '',
    'Por favor, me informe:',
    '1. Avaliação geral de equilíbrio e possíveis gargalos (CPU, GPU, memória RAM ou fonte).',
    '2. Estimativa de FPS médio esperado em jogos populares em 1080p (Full HD) e 1440p (Quad HD).',
    '3. Pontos de melhoria recomendados e o que falta se algum slot estiver vazio.',
  ].join('\n');

  return { displayMessage, prompt };
}
